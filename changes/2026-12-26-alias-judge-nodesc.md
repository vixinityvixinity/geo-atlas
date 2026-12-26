## alias-judge: also judge concepts without a description

The first judge run skipped the 1,100-odd concepts that have no description yet (e.g. Slump (geology)). `judge_aliases.py` now judges any concept that has Wikipedia names, using its summary or label in place of the description. Rerun resumes from verdicts.jsonl.
