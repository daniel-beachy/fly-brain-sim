# How crude can a whole-brain model of a fly get?

Every experiment here takes the whole-brain model of the fruit fly by Shiu et al. (Nature 2024; 127,400 neurons, 14.7 million connections), damages one thing, and asks whether four behaviors still come out as in the undamaged model.

## How to read this

**The four behaviors.** Real sensory neurons are switched on, and one output neuron is read.

| Behavior | Switched on | Read out |
|---|---|---|
| Sugar feeding | sugar-tasting neurons | MN9, a motor neuron that extends the mouthparts |
| Bitter blocking | sugar- and bitter-tasting neurons together | how much less MN9 fires than with sugar alone |
| Water feeding | water-tasting neurons | MN9 |
| Grooming | touch neurons on the antenna: one group that should trigger grooming, one that shouldn't | the difference between the two at aBN1, a neuron that starts grooming |

**The score** is 1 for the undamaged model. A behavior has **drifted** when its score is clearly outside 0.8 to 1.25, up or down, and is **lost** when it is clearly below 0.2 (or above 5). "Clearly" means that the whole 95% interval is outside. Almost everything else counts as **working**, so "works" means "not shown to be broken": in the quiet brain 62 of 1,163 working scores lie slightly outside 0.8 to 1.25, and with background activity 41 of 138 do, some by a lot. Twelve noisy scores are too uncertain to call; they count as neither working nor broken. A score below 0 for bitter blocking means that bitter made the model feed more.

**A draw** is one random choice of what to damage, say which neurons die. There are nine draws for every random kind of damage, and a break point counts only when at least two thirds of them agree. For dead neurons, switched signs and miscounts, one draw is a single injury that grows (a neuron that is dead at 5% is dead at 10% too), so agreement over several levels is not extra evidence. For missed synapses, every level is a new random choice.

**Percentages of different things.** One connection between two neurons is made of one or more synapses: half of the connections have just one, and the average is 3.6. 10% of the synapses, of the connections and of the neurons are therefore different amounts of damage.

## The short version

1. **When synapses are missed, the harm to feeding comes mostly from the lost input.** Miss 30% of all synapses at random and sugar feeding is gone in 9 of 9 draws (median score 0.05). Miss 50%, but strengthen what is left so that every neuron receives the same total as before, and sugar feeding works in 9 of 9 draws (median 1.00) and water feeding in 6. Grooming is less forgiving: even topped up, it drifts in about half of the draws from 30% missed on.
2. **Up to about a tenth of the neurons can die.** With 10% removed, each behavior still works in at least 6 of 9 draws, though all four together do so in only 5. Which neurons die matters a lot: at 35%, sugar feeding works in 3 draws, has drifted in 4 and is lost in 2.
3. **Wrong signs do a lot of harm.** A connection either excites or inhibits its target. Switch 10% of the connections to the other kind, and sugar feeding drifts or fails in 7 of 9 draws. Switch all the outgoing connections of 10% of the neurons, and it does so in 4 of 9.
4. **Rough strengths are enough for feeding, but not too rough.** With eight standard strengths instead of exact synapse counts, sugar and water feeding still work, though grooming has already drifted. With four, feeding has drifted too.
5. **A brain that is never quiet can miss more synapses.** With background activity, sugar and water feeding still work in 3 of 3 draws with 30% of the synapses missed. In the quiet brain, both are lost in 9 of 9.

## Where each behavior breaks

The mildest level at which at least two thirds of the random draws have drifted or are lost, in a quiet brain.

<!-- quiet table, written by scripts/analyze.py -->
| Damage | Sugar | Bitter blocking | Water | Grooming |
|---|---|---|---|---|
| Dead neurons | draws disagree from 20%, drifts either way at 35% | draws disagree from 35% | draws disagree from 10%, drifts either way at 35% | draws disagree from 20%, drifts either way at 35% |
| Missed synapses | drifts down at 20%, lost at 30% | not measurable at 30% | drifts down at 10%, lost at 20% | draws disagree from 10%, drifts down at 20%, lost at 50% |
| Missed synapses, input topped up | works up to 50% | works up to 50% | works up to 50% | draws disagree from 50% |
| Miscounted synapses (random error) | draws disagree from 100% | draws disagree from 50% | draws disagree from 25% | draws disagree from 50%, drifts either way at 100% |
| Coarser strengths (levels left) | drifts down at 4, lost at 2 | not measurable at 2 | drifts down at 4, lost at 2 | drifts down at 8 |
| Coarser strengths, input topped up | drifts down at 4 | drifts down at 2, (but works at 1) | drifts down at 1 | drifts down at 8, lost at 1, (but works at 4) |
| Switched connections | draws disagree from 5%, drifts down at 10%, lost at 25% | draws disagree from 10%, not measurable at 25% | draws disagree from 5%, drifts down at 10%, lost at 25% | draws disagree from 5%, drifts down at 10% |
| Switched neurons | draws disagree from 10%, drifts either way at 20% | draws disagree from 10% | draws disagree from 10%, drifts either way at 20% | draws disagree from 20% |
<!-- end of quiet table -->

- "Draws disagree" means that no verdict (working, broken, or not measurable) has two thirds of the draws.
- "Not measurable" is for bitter blocking when sugar no longer makes the model feed, so there is nothing to block.
- For coarser strengths, fewer levels means cruder, and each level is a single run.
- "(but works at ...)" marks a cruder or more damaged level at which the behavior came back inside the range. The curve is not smooth there; don't read it as recovery. With background activity it may simply be chance.

## What each experiment showed

**Dead neurons (E1).** At 5 and 10% dead, every draw in which sugar feeding drifts drifts *up*: the damaged model feeds too eagerly. From 35% on, all sugar drifts are down. At that level no draw keeps all four behaviors. Topping up the surviving input does not rescue them; it overshoots, and water feeding drifts up already at 10% dead (median 1.44).

**Switched connections and neurons (E2).** With 25% of the connections switched, sugar feeding is lost in 7 of 9 draws. Real maps guess for a whole neuron whether it excites or inhibits, so switching whole neurons is closer to a real mistake. That is milder: at 5%, sugar feeding works in 9 of 9 draws, against 5 of 9 for connections. At the higher levels, bitter blocking usually fails in the draws where it can still be measured, for example in 3 of 5 with 10% of the connections switched.

**Coarser strengths (E3).** With 8 strengths, sugar scores 0.96 and water 1.19, but grooming only 0.66. With 2 strengths both kinds of feeding are lost; if every neuron's total input is kept, 2 strengths still give half the sugar response (0.50).

**Reconstruction errors (E4).** Missed synapses are covered above. Water is the most sensitive to them: it has drifted at 10% and is lost at 20%. Miscounting is a different error: every connection keeps its place, but its strength is off by a random factor. Sugar feeding mostly survives that: with errors as large as the strengths themselves (100%), it works in 7 of 9 draws. The other three depend on the draw from 25 to 50% on.

**Simpler neurons (E5).** Three simplifications do not clearly push any behavior over the line: no delay between neurons (normally 1.8 ms), no rest period after a spike (normally 2.2 ms), and time steps ten times longer (1 ms). Several scores come close, though; the lowest is water at 0.77 with the longest time step. One simplification does break things. In the model, a spike reaches the next neuron as a wave that fades over a few milliseconds. If it arrives as a single jump instead, the sugar response doubles (2.13), bitter blocks less than half as well (0.41), and 10,523 neurons are active where the full model has 348.

**The assumed numbers (E6).** The delay and the rest period can be halved or raised by half without any behavior crossing the line. The firing threshold, the voltage at which a neuron fires, matters most. Put it 25% further away and water feeding is lost (0.06) and sugar halved (0.50); at 50% sugar is lost too. Put it 25% closer and water (1.40) and grooming (1.64) drift up. The membrane time constant, how quickly a neuron forgets its input, matters less: water drifts when it changes by 25% either way, sugar when it changes by 50%, and nothing is lost.

## With background activity

A real brain is never quiet. E7 adds random jitter to the voltage of every neuron (3 mV of noise, where the threshold is 7 mV away) and repeats the main experiments. About a quarter of all neurons then fire at least once in a second.

**This is a different yardstick.** The undamaged model with noise is the new 1, and it feeds more weakly: MN9 fires at 30 spikes a second with sugar, not 69. Its resting rate is taken off, and the score uses the middle trial, because in a few trials at rest or with water MN9 fires at about 100 a second. There are 3 draws, 10 trials per stimulus and 30 at rest, so this table is much rougher than the first. Missed synapses with topped-up input were run only at 50%.

<!-- noisy table, written by scripts/analyze.py -->
| Damage | Sugar | Bitter blocking | Water | Grooming |
|---|---|---|---|---|
| Dead neurons | drifts up at 10%, (but works at 20%) | works up to 50% | drifts either way at 20% | drifts either way at 50% |
| Missed synapses | drifts down at 50% | works up to 50% | works up to 50% | drifts down at 50% |
| Missed synapses, input topped up | works up to 50% | works up to 50% | works up to 50% | works up to 50% |
| Miscounted synapses (random error) | drifts up at 50% | drifts down at 100% | drifts either way at 100% | drifts down at 25%, lost at 100% |
| Coarser strengths (levels left) | drifts down at 4, lost at 1 | not measurable at 2 | drifts up at 8, lost at 1, (but works at 4) | drifts down at 8, (but works at 4) |
| Switched connections | draws disagree from 2%, drifts either way at 5% | draws disagree from 5%, lost at 10% | draws disagree from 5%, drifts either way at 10% | drifts down at 5%, (but works at 10%) |
| Switched neurons | drifts down at 5%, draws disagree from 20%, lost at 35% | drifts down at 10%, draws disagree from 20%, not measurable at 35% | drifts down at 5%, draws disagree from 20% | works up to 35% |
<!-- end of noisy table -->

- **Missed synapses do much less harm to feeding.** At 30% missed, all three draws still feed on sugar (0.93, 1.25 and 1.38) and water. A likely reason is that the jitter holds neurons closer to their threshold, so weaker input is still enough; this was not tested. At 50% missed, sugar feeding has dropped to a third (median 0.33).
- **For wrong signs there is no clear answer.** At 5% switched connections or neurons, sugar feeding has drifted in 2 of 3 draws, more than in the same draws without noise. But at 10% switched connections it holds up better with noise: none of the three draws is lost, against two without.
- **Miscounts push sugar feeding up.** With strengths off by 50%, the sugar response has a median of 1.65 and has drifted up in 2 of 3 draws. In the same three draws without noise the median is 1.18, and 1 of 3 has drifted up.
- **The output neuron can fire on its own.** Without any stimulus, MN9 fires above 60 spikes a second in 1 of 30 trials of the undamaged model. With 35% of the neurons switched it does so in 90% and 100% of the trials in two draws, and never in the third. That model "feeds" with nothing there to eat.

## How sure is this?

- **The simulator matches the authors' code.** The experiments use a compiled program because it is about 100 times faster. In 810 trials of the undamaged quiet model it gave the same number of spikes for every single neuron. With noise only averages can be compared, and those agree too.
- **The test can detect failure.** Shuffling who is connected to whom, while every neuron keeps its number of connections, loses both kinds of feeding and grooming in 3 of 3 draws.
- **Nine draws are few, and three are very few.** A break point like "35%" means "somewhere after the last level that worked, for most draws", not a precise number. The levels are coarse: nothing was run between 20 and 35% dead neurons.
- **The firmest results** are those where all draws agree by a wide margin: missed synapses end feeding in a quiet brain, and topped-up input saves sugar feeding.
- All checks: [results/checks.md](../results/checks.md). All scores: [results/summary.csv](../results/summary.csv), draw by draw in `results/E*/curves.csv`, and a few counts used above in [results/facts.json](../results/facts.json). The plan: [PLAN.md](PLAN.md).

## What this does not show

- It says when the *model* stops behaving like the undamaged *model*. It says nothing direct about when a real fly would.
- A living brain can adapt to damage. Nothing in this model learns, grows or adapts; "input topped up" is a crude stand-in for that.
- Four behaviors are a small part of what a fly does. Three of them are read from the same neuron, MN9, so they are not independent.
- The stimulated and readout neurons were never removed. A real injury would not spare them.
