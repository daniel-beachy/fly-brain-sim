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

**The score** is 1 for the undamaged model. A behavior has **drifted** when its score is clearly outside 0.8 to 1.25, up or down, and is **lost** when it is clearly below 0.2 (or above 5). "Clearly" means that the whole 95% interval is outside. Almost everything else counts as **working**, so "works" means "not shown to be broken": in the quiet brain 122 of 1,856 working scores lie outside 0.8 to 1.25 (between 0.69 and 1.31), and with background activity 41 of 138 do, some by a lot. Twelve noisy scores are too uncertain to call; they count as neither working nor broken. A score below 0 for bitter blocking means that bitter made the model feed more.

**A draw** is one random choice of what to damage, say which neurons die. In the quiet brain there are at least nine draws for every random kind of damage, and 27 at most of the levels near a break point (see "More draws" below). A break point counts only when at least two thirds of them agree. For dead neurons, switched signs and miscounts, one draw is a single injury that grows (a neuron that is dead at 5% is dead at 10% too), so agreement over several levels is not extra evidence. For missed synapses, every level is a new random choice.

**Percentages of different things.** One connection between two neurons is made of one or more synapses: half of the connections have just one, and the average is 3.6. 10% of the synapses, of the connections and of the neurons are therefore different amounts of damage.

## The short version

1. **When synapses are missed, the harm to feeding comes mostly from the lost input.** Miss 30% of all synapses at random and sugar feeding is gone in 9 of 9 draws (median score 0.05). Miss 50%, but strengthen what is left so that every neuron receives the same total as before, and sugar feeding works in 27 of 27 draws (median 1.01) and water feeding in 21. Grooming is less forgiving: even topped up, it works in only 15 of 27 at 50% missed.
2. **With a tenth of the neurons dead, most behaviors usually still work.** Sugar feeding does in 19 of 27 draws, bitter blocking in 23 and grooming in 22, but water feeding in only 15, and all four together in 12. Which neurons die matters a lot: at 35%, sugar feeding works in 7 draws, has drifted in 13 and is lost in 7.
3. **Wrong signs do a lot of harm.** A connection either excites or inhibits its target. Switch 10% of the connections to the other kind, and sugar feeding drifts or fails in 21 of 27 draws. Switch all the outgoing connections of 10% of the neurons, and it does so in 16 of 27.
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
- The verdicts rest on 27 draws at the levels listed in `results/E8/more_draws.csv` and on 9 at the others.
- For coarser strengths, fewer levels means cruder, and each level is a single run.
- "(but works at ...)" marks a cruder or more damaged level at which the behavior came back inside the range. The curve is not smooth there; don't read it as recovery. With background activity it may simply be chance.

## What each experiment showed

**Dead neurons (E1).** With little damage, sugar feeding drifts up more often than down: the damaged model feeds too eagerly. At 10% dead it has drifted up in 5 of 27 draws and down in 3. With more damage it mostly drops: at 35%, 2 draws are up, and 18 are down or lost. At that level no draw keeps all four behaviors. Topping up the surviving input does not rescue them; it overshoots, and at 20% dead water feeding has drifted up in 14 of 27 draws (median over all draws 1.34).

**Switched connections and neurons (E2).** With 25% of the connections switched, sugar feeding is lost in 21 of 27 draws. Real maps guess for a whole neuron whether it excites or inhibits, so switching whole neurons is closer to a real mistake. That is milder: at 5%, sugar feeding works in 9 of 9 draws, against 14 of 27 for connections. Part of that may be because the switched-on neurons were spared here, while switched connections can include theirs. At the higher levels, bitter blocking usually fails in the draws where it can still be measured, for example in 12 of 21 with 10% of the connections switched.

**Coarser strengths (E3).** With 8 strengths, sugar scores 0.96 and water 1.19, but grooming only 0.66. With 2 strengths both kinds of feeding are lost; if every neuron's total input is kept, 2 strengths still give half the sugar response (0.50).

**Reconstruction errors (E4).** Missed synapses are covered above. Water is the most sensitive to them: it has drifted at 10% and is lost at 20%. Miscounting is a different error: every connection keeps its place, but its strength is off by a random factor. Sugar feeding mostly survives that: with errors half as large as the strengths themselves (50%), it works in 19 of 27 draws. With errors as large (100%) the draws disagree: 16 work, 11 have drifted, and none is lost. The other three depend on the draw from 25 to 50% on.

**Simpler neurons (E5).** Three simplifications do not clearly push any behavior over the line: no delay between neurons (normally 1.8 ms), no rest period after a spike (normally 2.2 ms), and time steps ten times longer (1 ms). Several scores come close, though; the lowest is water at 0.77 with the longest time step. One simplification does break things. In the model, a spike reaches the next neuron as a wave that fades over a few milliseconds. If it arrives as a single jump instead, the sugar response doubles (2.13), bitter blocks less than half as well (0.41), and 10,523 neurons are active where the full model has 348.

**The assumed numbers (E6).** The delay and the rest period can be halved or raised by half without any behavior crossing the line. The firing threshold, the voltage at which a neuron fires, matters most. Put it 25% further away and water feeding is lost (0.06) and sugar halved (0.50); at 50% sugar is lost too. Put it 25% closer and water (1.40) and grooming (1.64) drift up; at 50% closer, water is halved instead (0.51). The membrane time constant, how quickly a neuron forgets its input, matters less: water drifts when it changes by 25% either way, sugar when it changes by 50%, and nothing is lost.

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

## Three extras

**More draws (E8).** Nine draws leave close calls, so 18 more were run at 19 levels: those where a verdict changes, and some next to them. The levels were chosen before the new draws ran, and the tables above use all 27. Of the 76 verdicts (19 levels, four behaviors), 18 changed: 15 to or from "draws disagree", and 3 from lost to drifted. None went straight from working to broken or back. What moved most:

- Water feeding no longer clearly survives 10% dead neurons: it works in 15 of 27 draws.
- Grooming is shakier than it looked with 10% of the synapses missed (works in 14 of 27, was 6 of 9), and steadier with 30% missed and the input topped up (21 of 27, was 4 of 9).
- With 35% of the neurons switched, sugar feeding is lost in 16 of 27 draws. That is short of two thirds, so it now counts as drifted, not lost.

Levels were picked because they were close, so some falling back was to be expected. The first nine and the 18 new draws are listed side by side in [more_draws.csv](../results/E8/more_draws.csv), with a 95% interval for the share of draws that break.

**Does stronger sugar help?** The score uses one sugar strength, 100 Hz. The same runs also have a weaker and a stronger taste. This is how fast MN9 fires, in spikes a second (the middle draw):

<!-- sugar table, written by scripts/analyze_extra.py -->
| Damage | Sugar 40 Hz | 60 Hz | 100 Hz | 200 Hz |
|---|---|---|---|---|
| None | 4 | 38 | 69 | 92 |
| 20% of synapses missed | 0 | 1 | 33 | 79 |
| Threshold 25% further away | 0 | 1 | 34 | 83 |
| 35% of neurons dead | 0 | 8 | 32 | 67 |
| 35% of neurons dead, input topped up | 36 | 53 | 70 | 87 |
| 10% of connections switched | 1 | 11 | 35 | 64 |
| 20% of neurons switched | 5 | 15 | 34 | 56 |
| Strengths off by 100% | 21 | 40 | 65 | 85 |
<!-- end of sugar table -->

- **Missing synapses make the model harder to wake.** With 20% missed, MN9 is silent at 40 Hz in 27 of 27 draws and almost silent at 60, but at 200 Hz it reaches 86% of its normal rate. Moving the firing threshold 25% further away gives nearly the same curve.
- **Dead neurons and wrong signs are made up for less.** At 200 Hz the middle draw reaches 73% with 35% dead neurons, 69% with 10% of the connections switched and 61% with 20% of the neurons switched. Draws vary a lot: with dead neurons, the middle half lies between 41 and 87 spikes a second, against 78 and 82 with missed synapses.
- **A good score can hide a change at faint tastes.** With strengths off by 100%, sugar feeding works in 16 of 27 draws. But at 40 Hz, where the undamaged model barely reacts (4 spikes a second), MN9 fires at 10 to 45 in all 16. The three draws of nine that work with 35% dead neurons and topped-up input do the same (28 to 36).

All kinds of damage are in [curve.csv](../results/sugar_curve/curve.csv).

**Which neurons go quiet when others die?** A dead neuron is silent, of course. This looks at the survivors: how much of their normal firing do they keep? It uses the 18 new draws and FlyWire's published neuron classes, which could be matched for 88% of the active neurons with sugar and water and 83% with grooming. The neurons that are switched on directly are left out.

- **With sugar, motor neurons lose the most among the larger classes.** With 35% dead, the surviving motor neurons keep 31% of their firing in the middle draw, the neurons that send signals down to the body (descending) 39%, and the central brain 64%. Motor neurons keep less than the central brain in 15 of 18 draws. That holds at all three levels, but each draw is one growing injury, so it isn't three confirmations. With water the difference is not clear (12 of 18 at 35%). A handful of sensory neurons that were not switched on do even worse with sugar: five of them, and at 35% dead they keep nothing in the middle draw.
- **The five neurons that send signals up from the body (ascending) lose nothing** with sugar in the middle draw, at any level.
- **Weakly firing neurons are silenced most easily.** With 20% dead and sugar, 58% of the survivors that normally fire 1 to 5 times a second drop below a fifth of their rate, against 16% of those above 20. That can't explain the motor neurons, which are among the strongest: 41 spikes a second on average.
- **Grooming fails by answering the wrong touch.** Even with 35% dead, the survivors that normally fire with the right touch keep their firing (111% in the middle draw), and so does aBN1 (115% over all 27 draws). Yet the score fell in 14 of the 27. In all 14, aBN1 had started to answer the touch neurons that shouldn't trigger grooming: 21 spikes a second in the middle draw, normally 0.5. Missed synapses do the opposite: with 20% missed, the right response fades to 56% and the wrong one stays low.
- **By cell type, the picture depends on the draw.** With sugar and 20% dead, 34 of the 177 types never dropped below a fifth of their normal firing, and 19 did in at least two thirds of the draws they survived. Nearly all types here are one or two neurons.

By class and by type, for sugar, water and grooming: [by_class.csv](../results/neuron_types/by_class.csv), [by_type.csv](../results/neuron_types/by_type.csv).

## How sure is this?

- **The simulator matches the authors' code.** The experiments use a compiled program because it is about 100 times faster. In 810 trials of the undamaged quiet model it gave the same number of spikes for every single neuron. With noise only averages can be compared, and those agree too.
- **The test can detect failure.** Shuffling who is connected to whom, while every neuron keeps its number of connections, loses both kinds of feeding and grooming in 3 of 3 draws.
- **Nine draws are few, and three are very few.** Going from 9 to 27 changed 18 of the 76 verdicts that were looked at again ("More draws" above). Levels that still have nine could shift too, though less often, because the closest calls were the ones picked. Everything with background activity rests on three. A break point like "35%" means "somewhere after the last level that worked, for most draws", not a precise number. The levels are coarse: nothing was run between 20 and 35% dead neurons.
- **The firmest results** are those where all draws agree by a wide margin: missed synapses end feeding in a quiet brain, and topped-up input saves sugar feeding.
- All checks: [results/checks.md](../results/checks.md). All scores: [results/summary.csv](../results/summary.csv), draw by draw in `results/E*/curves.csv`, and a few figures used above in [results/facts.json](../results/facts.json) and [results/E8/facts.json](../results/E8/facts.json). The plan: [PLAN.md](PLAN.md).

## What this does not show

- It says when the *model* stops behaving like the undamaged *model*. It says nothing direct about when a real fly would.
- A living brain can adapt to damage. Nothing in this model learns, grows or adapts; "input topped up" is a crude stand-in for that.
- Four behaviors are a small part of what a fly does. Three of them are read from the same neuron, MN9, so they are not independent.
- The stimulated and readout neurons were never removed, nor switched as whole neurons. A real injury would not spare them.
