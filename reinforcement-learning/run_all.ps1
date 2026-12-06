# Runs every method on the Fibonacci seeds (1, 2, 3, 5, 8) for 5000 episodes.
# REINFORCE / baseline runs are single-process and run in parallel;
# A3C runs one seed at a time (each seed uses 4 worker processes).
$seeds = 1, 2, 3, 5, 8
Set-Location $PSScriptRoot
$jobs = @()
foreach ($m in 'reinforce', 'baseline') {
    foreach ($s in $seeds) {
        $jobs += Start-Job { param($d, $m, $s) Set-Location $d; python pendulum_pg.py --method $m --seed $s --episodes 5000 } -ArgumentList $PSScriptRoot, $m, $s
    }
}
foreach ($s in $seeds) {
    python pendulum_pg.py --method a3c --seed $s --episodes 5000 --workers 4 --lr 5e-4 --tmax 20 | Select-Object -Last 1
}
Wait-Job $jobs | Out-Null
$jobs | Receive-Job | Where-Object { $_ -match 'done' }
