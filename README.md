# shottracker

a small command-line tool for logging basketball shooting sessions and seeing your own percentages by spot on the court.

i play pickup basketball and after every run i have a strong opinion about whether my shot is getting better. the problem is that opinion changes with my mood, not with my shot. this is the smallest thing that answers the question honestly: after each session you log what you shot from where, and it shows you your percentages by spot and zone, and how they move across sessions.

## what it does

- log makes/attempts by court spot (layup, free throw, elbows, baselines, corners, wings, top of the key)
- list your session history
- shooting percentages by spot and by zone, with the attempt count next to every percentage
- trends across sessions, overall or for one spot

## what it does not do (on purpose)

- **no comparisons to other players.** every number here comes from sessions you logged yourself. there is no "league average" and no pro benchmark, because comparing a sunday run to curated pro stats would just be lying with extra steps.
- **no guessing.** spots you have not logged do not appear in your stats. with no sessions at all it says so instead of printing fake zeros.
- **the sample data is fictional.** `sample_data.json` exists so you can try the commands before you have real sessions, and it says fictional in the file and in the output.

## usage

python 3, standard library only. your data lives in `~/.shottracker/sessions.json` (or pass `--data PATH`).

```bash
# after a session, log each spot you shot from
python3 shottracker.py log --spot right_corner_3 --makes 4 --attempts 8 --notes "pickup at the RSF"
python3 shottracker.py log --spot free_throw --makes 7 --attempts 10

# what you get back
python3 shottracker.py stats
```

```
by spot (only spots you have logged appear here):
  free_throw         7/10    70.0%
  right_corner_3     4/8     50.0%

by zone:
  three point    4/8     50.0%
  free throw     7/10    70.0%
```

```bash
python3 shottracker.py list          # session history
python3 shottracker.py trend         # overall percentage per session
python3 shottracker.py trend --spot left_wing_3   # one spot over time
python3 shottracker.py spots         # the court spots you can log against
```

trying it out before you have real sessions, using the included fictional sample:

```
$ python3 shottracker.py --data sample_data.json trend --spot left_wing_3
trend for spot: left_wing_3 (per session):
  2026-11-01    3/10    30.0%
  2026-11-08    4/10    40.0%
  2026-11-15    5/10    50.0%
```

(again: those three sessions are fictional. your real ones go in your own data file.)

## tests

```bash
python3 -m unittest -v
```

14 tests, standard library only, covering the logging rules (no makes over attempts, no unknown spots, real dates), the stats math, the zone rollups, trend ordering, and the fictional sample data path.
