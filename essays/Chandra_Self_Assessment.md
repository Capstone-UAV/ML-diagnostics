# Self-Assessment Essay: Abhishek Chandra

**Team:** AeroSense (Abhishek Chandra, Taha Momayiz, Muslim Khzir). **Advisor:** Prissha Chawla. **Term:** Fall 2026, CS 5001.

> Draft written with Claude from the project record, 2026-12-01. **[Abhishek: rewrite in your own words before submitting; the facts are checked, the voice is not yours yet.]**

## My contribution

I owned the data and model side of AeroSense: the test plan and Design of Experiments workbook, the sensor placement study (TP1A), the feature extractor, the detector, and model training, plus the run recorder in the design. I also wrote most of the course documents (D0 to D2, the requirements and specification, the plan, the ethics statement, and this report) and kept them in the ML repository. In November I built the real-time detector that runs the trained model on the live sensor stream, with a replay mode so a live run can be checked offline.

## What I learned

The biggest lesson was that a model comparison is only as fair as its split. Following Prissha's brief, arm 4 and every fault run stayed test only, and the cutoff came from healthy groups left out of training, so no fault data touched the threshold. I still made the mistake once: my curve of accuracy against the number of training pairings changed its test mix from point to point, and I had to redo it with a fixed test set, which gave a lower and more honest curve. I also learned to report one agreed operating point instead of the best-looking one, and to keep an awkward run (S1-L4, where the RPM dropped) reported apart instead of deleting it.

On the engineering side I learned how much a sensor rig decides before any model runs: the microphone sample rate was mislabeled in the first recordings, the ADC clipped until the gain was changed, and two ESP32 boards have unsynchronized clocks. None of this was in the design documents, and each one would have quietly ruined a model result.

## A decision I am proud of

Dropping the 1D CNN autoencoder from our own design. D1 planned it because the lab papers used it, but in the R2 comparison it did no better than chance on our data, while a Mahalanobis distance detector on simple spectral features reached a pooled AUC of 0.90 and runs in about 0.25 s per verdict. Changing the plan meant rewriting parts of the specification, but it gave us a model we can explain and run live.

## A decision I would make differently

I would have built the live detector with raw-data saving from the first day. The first live run on November 18 gave a false FAULT DETECTED on a healthy arm, and because no raw data was saved we could not replay it to find out why. Raw saving was added on November 27.

## The part of the design I am least sure of

Whether the detector behaves the same live as it does on recordings. Replayed recordings of the same arm score around 5 to 6; the live run scored 34 to 40. The plan is to replay the saved raw data from the November 30 live runs, count only verdicts after warm-up, and agree pass numbers with the advisor before looking at the results.
