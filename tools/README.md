# tools/

| File | Purpose |
|---|---|
| `kosum.py` | Run wrapper: launches one command, records its configuration, stamps and metrics in `runs/<run>/` |
| `kuyruk.py` | Queue runner: executes the run queues in `queues/` in order |
| `beklenti_kontrol.py` | Checks each queue against the expectation file written before it started |
| `restore_layout.py` | Creates the original (Turkish) workspace folder names as links, so the scripts run unchanged |
| `verify_preregistration.py` | Checks every SHA-256 fingerprint (`*.sha256`) in the repository |
