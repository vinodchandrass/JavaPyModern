# Portable FE03 replay (B01–B02 candidate)
Requires existing r14_reproduction directory. No upstream data or binaries included. Obtain the original authorised PROMISE tree and PMD 7.17.0 separately; exact upstream revision and PMD distribution checksum remain unverified. Recorded Python 3.11.18 and dependency versions are listed; availability not tested. Use a fresh environment and fresh output directory. From repository root, in PowerShell:

```powershell
python -m pip install -r r14_replay/classifier/requirements-recorded.txt
python r14_replay/check_inputs.py --dataset D:/EMSE_PhaseE1/PROMISE-dataset-main/PROMISE
python r14_replay/classifier/run_portable.py --root r14_replay/classifier --dataset D:/EMSE_PhaseE1/PROMISE-dataset-main/PROMISE --pmd D:/EMSE_PhaseE1/JSS_FE03_PMD/pmd-bin-7.17.0/bin/pmd.bat --out D:/EMSE_PhaseE1/FE03_replay_new
python r14_replay/compare_classifier.py D:/EMSE_PhaseE1/FE03_replay_new
```
On Linux supply the PMD executable instead of pmd.bat. The original estimator settings are unchanged. Preflight checks label hashes and source counts, not source identity. Comparison checks all 144 confusion matrices, not probability-level or bootstrap equivalence. No full execution has been performed on this package. Historical, R14 and lifecycle replay remain separate pending tasks. Do not publish until reviewed and tested.
