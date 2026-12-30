# stack

Stack records, in JSON, checked by `tools/build-plan/check_build_records.py` and `tools/stack/check_stack.py`.

- `stack-register.json`: every tool and package with its exact version, licence, decision and the files that pin it
- `part-pages.json`, `part-answers.json`: one signed page for each new part, and the answers that all parts of a kind share
- `part-approvals.json`: who approved each part; only the Developer can, and the parts that still wait stand there as waiting
- `source-list.json`: the address and fingerprint of the source of Flutter, Python and every library in the app; the copies wait for the Developer's yes, `config/scripts/copy_sources.py`
- `part-pages-in-use.json`: the pages of the parts that were in use before, written by `tools/stack/gen_part_pages.py`; a signature counts for one version
- `decision-matrix.json`: options, scores and reasons; `tools/stack/gen_decisions.py` writes the decision records of the parts from it; the numbers of the requirements stand in the register
- `library-judgements.json`: by hand for each part: our use, unsafe settings, days to replace it, and why a part with a bad mark stays
- `library-marks.json`: the public facts and the marks from 1 to 5 of each part, written by `tools/stack/gen_library_marks.py`; run it when a part is added or raised
- `library-options.json`: by hand for each choice: the needs, what we already have, the options we did not choose, and why ours stays where the facts speak for another one
- `library-option-facts.json`: the same public facts for those options, written by `tools/stack/gen_library_options.py`; run it when a choice is added or opened again
- `licences.json`: allowed licences and the exceptions
- `compatibility.json`: the version set that was built and tested together
- `lock-record.json`: the stack lock with a checksum of every locked file, written by `tools/stack/update_lock.py`
- `engine-spike.json`: the trial of the Python engine inside the Flutter app
