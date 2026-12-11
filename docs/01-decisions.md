# Day 1 decisions

Fill this in yourself. Each answer should be one or two sentences in your own words.

## Fields (10 chosen in src/docintel/fields.py)
- Why these 10 and not the other 31?
- Which 3 do you expect to be hardest, and why?

## Split (scripts/prepare_data.py, seed 42)
- dev 30 contracts: used for prompt iteration.
- test 40 contracts: not looked at until Day 9.
- Why must the test set stay untouched during prompt work?

## Known limitation
CUAD labels are text spans, not normalized values. Gold values for the test set
are written by hand on Day 2 (gold/*.json).
