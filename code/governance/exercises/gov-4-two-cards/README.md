# GOV-4 exercise 3, Part C: two model cards

Use Python 3 (standard library only). From this directory run:

    python3 reproduce.py holdouts.csv

Expected output:

    Run A: 26 periods, 5720 rows, 219 positives; ROC AUC 0.781 (90% interval 0.754 to 0.805); 499/499 valid resamples, seed 42
    Run B: 12 periods, 1440 rows, 50 positives; ROC AUC 0.781 (90% interval 0.724 to 0.826); 499/499 valid resamples, seed 42

The CSV contains synthetic rows only. Each row records the run, ISO week, default label (1 means default) and score. The script resamples whole weeks with replacement and skips single-class samples. It uses the stored predictions without fitting a model.

To recreate the data in a separate file, run:

    python3 make_data.py regenerated.csv 86 5

The two generation seeds were selected so both AUCs round to 0.781. The bootstrap uses seed 42 independently for each run.
