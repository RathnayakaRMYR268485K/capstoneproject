"""
Policy-gradient experiments on InvertedPendulum-v4 (Gymnasium / MuJoCo).

Methods
  reinforce : vanilla REINFORCE exactly as in the Gymnasium tutorial
              (16-32 tanh policy net, AdamW lr=1e-4, gamma=0.99, MC returns G_t).
  baseline  : REINFORCE with a state-value baseline b(s_t) = V^pi(s_t), i.e. the
              expected return from s_t under the current policy, learned by a
              critic network regressed onto the Monte-Carlo returns.
  a3c       : Asynchronous Advantage Actor-Critic (Mnih et al., 2016): several
              worker processes, each with its own environment copy, compute
              n-step advantage actor-critic gradients and apply them
              asynchronously (Hogwild-style) to a shared global network.

Usage
  python pendulum_pg.py --method reinforce --seed 1
  python pendulum_pg.py --method a3c --seed 1 --workers 4
Results are saved to results/<method>/seed_<seed>.npy (one return per episode).
"""
import argparse
import os
import random
import time
import warnings

import gymnasium as gym
import numpy as np
import torch
import torch.multiprocessing as mp
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Normal

warnings.filterwarnings("ignore")

ENV_ID = "InvertedPendulum-v4"
GAMMA = 0.99
EPS = 1e-6
HERE = os.path.dirname(os.path.abspath(__file__))


# --------------------------------------------------------------------------- #
# Networks (same architecture as the tutorial's Policy_Network)
# --------------------------------------------------------------------------- #
class PolicyNet(nn.Module):
    def __init__(self, obs_dim, act_dim, h1=16, h2=32):
        super().__init__()
        self.shared = nn.Sequential(nn.Linear(obs_dim, h1), nn.Tanh(),
                                    nn.Linear(h1, h2), nn.Tanh())
        self.mean = nn.Linear(h2, act_dim)
        self.std = nn.Linear(h2, act_dim)

    def forward(self, x):
        f = self.shared(x)
        return self.mean(f), F.softplus(self.std(f)) + EPS


class ValueNet(nn.Module):
    def __init__(self, obs_dim, h1=16, h2=32):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(obs_dim, h1), nn.Tanh(),
                                 nn.Linear(h1, h2), nn.Tanh(),
                                 nn.Linear(h2, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


class ActorCritic(nn.Module):
    def __init__(self, obs_dim, act_dim):
        super().__init__()
        self.pi = PolicyNet(obs_dim, act_dim)
        self.v = ValueNet(obs_dim)


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def discounted_returns(rewards, gamma=GAMMA, bootstrap=0.0):
    out = np.zeros(len(rewards), dtype=np.float32)
    R = bootstrap
    for t in reversed(range(len(rewards))):
        R = rewards[t] + gamma * R
        out[t] = R
    return out


# --------------------------------------------------------------------------- #
# REINFORCE (with or without the V(s_t) baseline)
# --------------------------------------------------------------------------- #
def run_reinforce(seed, n_episodes, use_baseline, log):
    torch.set_num_threads(1)
    set_seed(seed)
    env = gym.make(ENV_ID)
    obs_dim, act_dim = env.observation_space.shape[0], env.action_space.shape[0]
    policy = PolicyNet(obs_dim, act_dim)
    opt_pi = torch.optim.AdamW(policy.parameters(), lr=1e-4)
    if use_baseline:
        value = ValueNet(obs_dim)
        opt_v = torch.optim.AdamW(value.parameters(), lr=1e-3)

    ep_returns = np.zeros(n_episodes, dtype=np.float32)
    obs, _ = env.reset(seed=seed)
    for ep in range(n_episodes):
        if ep > 0:
            obs, _ = env.reset()
        states, actions, rewards = [], [], []
        done = False
        while not done:
            s = torch.as_tensor(obs, dtype=torch.float32)
            with torch.no_grad():
                mu, std = policy(s)
                a = Normal(mu, std).sample()
            obs, r, term, trunc, _ = env.step(a.numpy())
            states.append(s); actions.append(a); rewards.append(r)
            done = term or trunc

        # Gradient computation on the whole episode in one batch (identical
        # gradient to accumulating per-step log-probs as in the tutorial).
        S = torch.stack(states); A = torch.stack(actions)
        G = torch.as_tensor(discounted_returns(rewards))
        mu, std = policy(S)
        logp = Normal(mu, std).log_prob(A).sum(-1)

        if use_baseline:
            v = value(S)
            adv = G - v.detach()                       # G_t - V^pi(s_t)
            loss_v = F.mse_loss(v, G)
            opt_v.zero_grad(); loss_v.backward(); opt_v.step()
        else:
            adv = G

        loss_pi = -(logp * adv).sum()
        opt_pi.zero_grad(); loss_pi.backward(); opt_pi.step()

        ep_returns[ep] = sum(rewards)
        if (ep + 1) % 250 == 0:
            log(f"ep {ep+1:5d}  avg50 {ep_returns[ep-49:ep+1].mean():7.1f}")
    env.close()
    return ep_returns


# --------------------------------------------------------------------------- #
# A3C
# --------------------------------------------------------------------------- #
class SharedAdam(torch.optim.Adam):
    """Adam whose moment estimates live in shared memory (as in A3C)."""

    def __init__(self, params, lr=1e-4):
        super().__init__(params, lr=lr)
        for group in self.param_groups:
            for p in group["params"]:
                st = self.state[p]
                st["step"] = torch.zeros(1)
                st["exp_avg"] = torch.zeros_like(p.data)
                st["exp_avg_sq"] = torch.zeros_like(p.data)
                st["step"].share_memory_()
                st["exp_avg"].share_memory_()
                st["exp_avg_sq"].share_memory_()


def a3c_worker(rank, seed, gnet, opt, counter, returns_arr, lock, n_episodes,
               t_max, beta, max_grad):
    torch.set_num_threads(1)
    wseed = seed * 1000 + rank
    set_seed(wseed)
    env = gym.make(ENV_ID)
    obs_dim, act_dim = env.observation_space.shape[0], env.action_space.shape[0]
    lnet = ActorCritic(obs_dim, act_dim)
    obs, _ = env.reset(seed=wseed)
    ep_ret = 0.0

    while counter.value < n_episodes:
        lnet.load_state_dict(gnet.state_dict())         # sync with global
        states, actions, rewards = [], [], []
        bootstrap_obs, terminal = None, False
        for _ in range(t_max):
            s = torch.as_tensor(obs, dtype=torch.float32)
            with torch.no_grad():
                mu, std = lnet.pi(s)
                a = Normal(mu, std).sample()
            obs, r, term, trunc, _ = env.step(a.numpy())
            states.append(s); actions.append(a); rewards.append(r)
            ep_ret += r
            if term or trunc:
                terminal = term
                bootstrap_obs = None if term else obs
                with lock:
                    if counter.value < n_episodes:
                        returns_arr[counter.value] = ep_ret
                        counter.value += 1
                obs, _ = env.reset()
                ep_ret = 0.0
                break
        else:
            bootstrap_obs = obs

        # n-step bootstrapped targets
        if terminal or bootstrap_obs is None:
            R = 0.0
        else:
            with torch.no_grad():
                R = lnet.v(torch.as_tensor(bootstrap_obs, dtype=torch.float32)).item()
        G = torch.as_tensor(discounted_returns(rewards, bootstrap=R))

        S = torch.stack(states); A = torch.stack(actions)
        mu, std = lnet.pi(S)
        dist = Normal(mu, std)
        logp = dist.log_prob(A).sum(-1)
        v = lnet.v(S)
        adv = G - v
        loss = (-(logp * adv.detach()).sum()
                + 0.5 * adv.pow(2).sum()
                - beta * dist.entropy().sum())

        lnet.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(lnet.parameters(), max_grad)
        opt.zero_grad()
        for lp, gp in zip(lnet.parameters(), gnet.parameters()):
            gp._grad = lp.grad.clone()
        opt.step()                                       # asynchronous update
    env.close()


def run_a3c(seed, n_episodes, n_workers, log, t_max=20, beta=1e-3,
            lr=1e-4, max_grad=40.0):
    set_seed(seed)
    env = gym.make(ENV_ID)
    obs_dim, act_dim = env.observation_space.shape[0], env.action_space.shape[0]
    env.close()
    gnet = ActorCritic(obs_dim, act_dim)
    gnet.share_memory()
    opt = SharedAdam(gnet.parameters(), lr=lr)
    counter = mp.Value("i", 0)
    returns_arr = mp.Array("d", n_episodes)
    lock = mp.Lock()
    procs = []
    for rank in range(n_workers):
        p = mp.Process(target=a3c_worker,
                       args=(rank, seed, gnet, opt, counter, returns_arr, lock,
                             n_episodes, t_max, beta, max_grad))
        p.start(); procs.append(p)
    last = 0
    while any(p.is_alive() for p in procs):
        time.sleep(2)
        c = counter.value
        if c // 250 > last // 250:
            arr = np.frombuffer(returns_arr.get_obj())[:c]
            log(f"ep {c:5d}  avg50 {arr[-50:].mean():7.1f}")
        last = c
    for p in procs:
        p.join()
    return np.frombuffer(returns_arr.get_obj()).astype(np.float32).copy()


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["reinforce", "baseline", "a3c"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--episodes", type=int, default=5000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--lr", type=float, default=5e-4, help="A3C learning rate")
    ap.add_argument("--tmax", type=int, default=20, help="A3C rollout length")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    args = ap.parse_args()

    out_dir = os.path.join(args.out, args.method)
    os.makedirs(out_dir, exist_ok=True)
    log_path = os.path.join(out_dir, f"seed_{args.seed}.log")
    logf = open(log_path, "w")

    def log(msg):
        line = f"[{args.method} seed {args.seed}] {msg}"
        print(line, flush=True); logf.write(line + "\n"); logf.flush()

    t0 = time.time()
    if args.method == "a3c":
        rets = run_a3c(args.seed, args.episodes, args.workers, log,
                       t_max=args.tmax, lr=args.lr)
    else:
        rets = run_reinforce(args.seed, args.episodes, args.method == "baseline", log)
    np.save(os.path.join(out_dir, f"seed_{args.seed}.npy"), rets)
    log(f"done in {time.time() - t0:.0f}s, final avg100 {rets[-100:].mean():.1f}")
    logf.close()


if __name__ == "__main__":
    main()
