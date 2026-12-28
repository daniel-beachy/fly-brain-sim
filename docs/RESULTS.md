# How crude can a whole-brain model of a fly get?

Every experiment here takes the whole-brain model of the fruit fly by Shiu et al. (Nature 2024; 127,400 neurons, 14.7 million connections), damages one thing, and asks whether four behaviors still come out as in the undamaged model. "Undamaged" is always 1. A behavior **works** between 0.8 and 1.25, has **drifted** outside that, and is **lost** below 0.2. How this is scored: [PLAN.md](PLAN.md). Checks that the setup can be trusted: [results/checks.md](../results/checks.md).

## The short version

1. **What the model needs most is enough input, not every synapse.** Miss 30% of all synapses at random and sugar feeding is gone in 9 of 9 random draws (median score 0.05). Miss 50%, but strengthen what is left so that every neuron receives the same total as before, and sugar feeding scores 1.00, again in 9 of 9 draws inside the working range. Most of what missing synapses do to this model is weaken it; they hardly scramble it.
2. **Up to about a tenth of the neurons can die.** With 10% of neurons removed, each behavior still works in at least 6 of 9 draws. After that, which neurons die matters more than how many: with 35% gone, sugar feeding works in 3 draws, has drifted in 4 and is lost in 2.
3. **Wrong signs are the most harmful errors.** Switching 10% of the connections between exciting and inhibiting makes sugar feeding drift or fail in 7 of 9 draws. Switching whole neurons is milder: with 5% of the neurons switched, sugar feeding works in 9 of 9 draws.
4. **Rough strengths are enough, but not too rough.** Eight standard strengths instead of exact synapse counts keep both feeding behaviors working; four don't.
5. **Water feeding is the fragile one, bitter blocking the sturdy one.** Water breaks as early as sugar or earlier in seven of the eight rows below. Bitter blocking never breaks in two thirds of the draws as long as there is feeding left to block, except when strengths are cut to 2 levels and topped up. But in single draws it does fail, from dead neurons, wrong signs and miscounts alike.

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
| Coarser strengths, input topped up | drifts 4 | drifts 2 | drifts 1 | drifts 8, lost 1 |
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

<!-- E7 -->

## How sure is this?

- **The simulator is right.** The experiments use a compiled program instead of the authors' code, because it is about 100 times faster. In 810 test trials it gave the same number of spikes for every single neuron.
- **Every score has an interval** from 30 trials, and a break only counts if the whole interval is outside the band.
- **Nine draws are few.** For dead neurons and switched signs the draws disagree strongly. A break point like "35%" means "somewhere between the last level that worked and this one, for most draws", not a precise number.
- **The levels are coarse.** Between 20 and 35% dead neurons nothing was run.

## What this does not show

- It says when the *model* stops behaving like the undamaged *model*. It says nothing direct about when a real fly would.
- The fly's brain could make up for damage. The model can't: nothing in it learns, grows or adapts. "Input topped up" is a crude stand-in for that.
- Four behaviors, each read from one neuron, are a small part of what a fly does. Two of them share the same output neuron and much of the same circuit.
- The stimulated and readout neurons were never removed. A real injury would not spare them.
