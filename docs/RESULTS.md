# How crude can a whole-brain model of a fly get?

Every experiment here takes the whole-brain model of the fruit fly by Shiu et al. (Nature 2024; 127,400 neurons, 14.7 million connections), damages one thing, and asks whether four behaviors still come out as in the undamaged model. "Undamaged" is always 1. A behavior **works** between 0.8 and 1.25, has **drifted** outside that, and is **lost** below 0.2. How this is scored: [PLAN.md](PLAN.md). Checks that the setup can be trusted: [results/checks.md](../results/checks.md).

## The short version

1. **What the model needs most is enough input, not every synapse.** In a quiet brain, miss 30% of all synapses at random and sugar feeding is gone in 9 of 9 random draws (median score 0.05). Miss 50%, but strengthen what is left so that every neuron receives the same total as before, and sugar feeding scores 1.00, again in 9 of 9 draws inside the working range. Most of what missing synapses do to this model is weaken it; they hardly scramble it.
2. **Up to about a tenth of the neurons can die.** With 10% of neurons removed, each behavior still works in at least 6 of 9 draws. After that, which neurons die matters more than how many: with 35% gone, sugar feeding works in 3 draws, has drifted in 4 and is lost in 2.
3. **Wrong signs are the most harmful errors.** Switching 10% of the connections between exciting and inhibiting makes sugar feeding drift or fail in 7 of 9 draws. Switching whole neurons is milder: with 5% of the neurons switched, sugar feeding works in 9 of 9 draws.
4. **Rough strengths are enough, but not too rough.** Eight standard strengths instead of exact synapse counts keep both feeding behaviors working; four don't.
5. **A brain that is never quiet changes the picture.** With background activity, the model feeds normally even with 30% of its synapses missed. Wrong signs do more harm: 5% of the connections are then enough to upset sugar feeding in 2 of 3 draws.
6. **Water feeding is the fragile one, bitter blocking the sturdy one.** Water breaks as early as sugar or earlier in seven of the eight rows below. Bitter blocking never breaks in two thirds of the draws as long as there is feeding left to block, except when strengths are cut to 2 levels and topped up. But in single draws it does fail, from dead neurons, wrong signs and miscounts alike.

## Where each behavior breaks

The first level at which at least two thirds of the random draws have drifted or are lost.

<!-- quiet table, written by scripts/analyze.py -->
| Damage | Sugar | Bitter blocking | Water | Grooming |
|---|---|---|---|---|
| Dead neurons | drifts 35% | draws disagree from 20% | drifts 35% | drifts 35% |
| Missed synapses | drifts 20%, lost 30% | not measurable at 30% | drifts 10%, lost 20% | drifts 20%, lost 50% |
| Missed synapses, input topped up | holds to 50% | holds to 50% | holds to 50% | draws disagree from 30% |
| Miscounted synapses (random error) | holds to 100% | draws disagree from 50% | drifts 50% | drifts 100% |
| Coarser strengths (levels left) | drifts 4, lost 2 | not measurable at 2 | drifts 4, lost 2 | drifts 8 |
| Coarser strengths, input topped up | drifts 4 | drifts 2, works again at 1 | drifts 1 | drifts 8, lost 1, works again at 4 |
| Switched connections | drifts 10%, lost 25% | draws disagree from 5%, not measurable at 25% | drifts 10%, lost 25% | drifts 10% |
| Switched neurons | drifts 20%, lost 35% | draws disagree from 20%, not measurable at 35% | lost 20% | draws disagree from 20% |
<!-- end of quiet table -->

"Draws disagree" means that fewer than two thirds of the draws still work, but fewer than two thirds have broken in the same way. "Not measurable" is for bitter blocking when sugar no longer makes the model feed, so there is nothing to block.

## What each experiment showed

**Dead neurons (E1).** Damage to feeding is a lottery. With half of all neurons gone, two of nine draws still feed on sugar within the working range and three have lost it. Topping up the surviving input does not rescue the behaviors; it overshoots, and water feeding drifts already at 10% dead (median 1.44).

**Switched connections and neurons (E2).** With 25% of connections switched, sugar feeding is lost in 7 of 9 draws. A real connectome assigns a neuron's transmitter as a whole, so the second test, switching whole neurons, is closer to a real mistake. There, nothing breaks in two thirds of the draws until 20%, at which point water is lost and sugar has drifted.

**Coarser strengths (E3).** This test has no randomness, so each level is one run. With 8 strengths, sugar scores 0.96 and water 1.19, but grooming has drifted to 0.66. With 2 strengths feeding is lost; if every neuron's total input is kept, 2 strengths still give half the sugar response (0.50).

**Reconstruction errors (E4).** Missed synapses are covered above. Miscounting is a different error: every connection keeps its place but its strength is off by a random factor. Sugar feeding shrugs it off: even with errors as large as the strengths themselves (100%), it works in 7 of 9 draws. Water, grooming and bitter blocking depend on the draw from 25 to 50% on.

**Simpler neurons (E5).** Leaving out the 1.8 ms delay between neurons, or the rest period after a spike, or taking steps ten times longer (1 ms), does not push any behavior past the drift line. Leaving out the synaptic filter, so that input arrives as a jump, does: the sugar response doubles (2.13), bitter blocks less than half as well (0.41), and 10,523 neurons are active where the full model has 348.

**The assumed numbers (E6).** The delay and the rest period can be halved or raised by half without consequence. The firing threshold cannot: 25% further from rest, water feeding is lost (0.06) and sugar halved (0.50); at 50% sugar is lost too. The membrane time constant lies in between.

## With background activity

A real brain is never quiet, so E7 adds random activity to every neuron (3 mV of noise; about 27% of all neurons then fire at least once in a second) and repeats the main experiments. Scores are again relative to the undamaged model, this time with the same background activity. Each level has 3 random draws, not 9, so this table is rougher than the one above.

<!-- noisy table, written by scripts/analyze.py -->
| Damage | Sugar | Bitter blocking | Water | Grooming |
|---|---|---|---|---|
| Dead neurons | drifts 10%, works again at 20% | holds to 50% | drifts 20% | drifts 50% |
| Missed synapses | drifts 50% | holds to 50% | holds to 50% | drifts 50% |
| Missed synapses, input topped up | holds to 50% | holds to 50% | holds to 50% | holds to 50% |
| Miscounted synapses (random error) | drifts 50% | drifts 100% | drifts 100% | drifts 25%, lost 100% |
| Coarser strengths (levels left) | drifts 4, lost 1 | not measurable at 2 | drifts 8, lost 1, works again at 4 | drifts 8, works again at 4 |
| Switched connections | drifts 5% | lost 10% | drifts 10% | drifts 5%, works again at 10% |
| Switched neurons | drifts 5%, lost 35% | drifts 10%, not measurable at 35% | drifts 5% | holds to 35% |
<!-- end of noisy table -->

- **Missed synapses hurt far less.** With 30% of synapses missed, sugar and water feeding still work in 3 of 3 draws (medians 1.25 and 1.14). In the quiet brain, both were lost in 9 of 9. A likely reason is that background activity holds neurons closer to their threshold, so weaker input is still enough; this was not tested directly. At 50% missed, sugar feeding has dropped to a third (0.33).
- **Wrong signs hurt earlier.** With 5% of the connections or neurons switched, sugar feeding has drifted in 2 of 3 draws; in the quiet brain that took 10% of the connections or 20% of the neurons. With 10% of the connections switched, bitter no longer blocks feeding at all (median −0.16; lost in 2 of 3 draws and drifted in the third).
- **Miscounts and dead neurons now push sugar feeding up.** With strengths off by 50%, the sugar response is typically 1.66 times normal; with 10% of neurons dead it is 2.53 times normal, though the three draws range from 1.42 to 3.51.
- **The output neuron can fire on its own.** With background activity, MN9 fires above 60 Hz without any stimulus in 1 of 30 trials of the undamaged model. With 35% of the neurons switched, it does so in 63% of trials: the model "feeds" with nothing there to eat.

So the answer to "does background activity make the model more fragile?" is: for wrong signs, yes; for missed synapses, the opposite.

## How sure is this?

- **The simulator is right.** The experiments use a compiled program instead of the authors' code, because it is about 100 times faster. In 810 test trials it gave the same number of spikes for every single neuron.
- **Every score has an interval** from 30 trials, and a break only counts if the whole interval is outside the band.
- **The noisy runs are weaker evidence:** 3 draws and 10 trials per level, and strong differences between trials. "2 of 3 draws" can easily be luck. The missed-synapse result is the firmest: all three draws agree at 10, 20 and 30%.
- **Nine draws are few.** For dead neurons and switched signs the draws disagree strongly. A break point like "35%" means "somewhere between the last level that worked and this one, for most draws", not a precise number.
- **The levels are coarse.** Between 20 and 35% dead neurons nothing was run.

## What this does not show

- It says when the *model* stops behaving like the undamaged *model*. It says nothing direct about when a real fly would.
- The fly's brain could make up for damage. The model can't: nothing in it learns, grows or adapts. "Input topped up" is a crude stand-in for that.
- Four behaviors, each read from one neuron, are a small part of what a fly does. Two of them share the same output neuron and much of the same circuit.
- The stimulated and readout neurons were never removed. A real injury would not spare them.
