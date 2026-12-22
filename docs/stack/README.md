# stack

Stack records, in JSON, checked by `tools/build-plan/check_build_records.py` and `tools/stack/check_stack.py`.

- `stack-register.json`: every tool and package with its exact version, licence, decision and the files that pin it
- `decision-matrix.json`: options, scores and reasons; `tools/stack/gen_decisions.py` writes `docs/adr/0006` to `0022` from it
- `licences.json`: allowed licences and the exceptions
- `compatibility.json`: the version set that was built and tested together
- `lock-record.json`: the stack lock with a checksum of every locked file, written by `tools/stack/update_lock.py`
- `engine-spike.json`: the trial of the Python engine inside the Flutter app
