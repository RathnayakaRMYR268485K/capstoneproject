# Policy gradients on InvertedPendulum-v4

Extends the REINFORCE agent from the Gymnasium MuJoCo tutorial
(https://gymnasium.farama.org/tutorials/training_agents/mujoco_reinforce/) with:

1. **REINFORCE + baseline**: the policy is updated with `G_t - V(s_t)`, where
   `V(s_t)` (the expected return from `s_t` under the current policy) is learned by a critic network.
2. **A3C**: Asynchronous Advantage Actor-Critic with 4 worker processes that update a
   shared network asynchronously, using 20-step bootstrapped returns.

Every method runs for 5000 episodes on the Fibonacci seeds 1, 2, 3, 5, 8.

## Files

| File | Purpose |
|---|---|
| `pendulum_pg.py` | All three algorithms (`--method reinforce|baseline|a3c --seed N`) |
| `run_all.ps1` | Runs every method on every seed |
| `plot_results.py` | Reward-vs-episode plots and summary statistics → `figures/` |
| `build_report.py` | Builds `report.pdf` from the figures (discussion text in `report_text.json`) |

## Running

```
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File run_all.ps1
python plot_results.py
python build_report.py
```
