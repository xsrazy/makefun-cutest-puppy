# Strategy: Draw the Cutest Puppy

## The judge's brief, in one line

An AI judge compares images head-to-head and picks the cuter one at first
glance, weighing in order: (1) cuteness at first glance, (2) craft,
(3) originality, (4) fit to the theme. No ties, no second chances — the
image has to win the "aww" in the first half-second.

## How this entry plays that game

**1. Lead with the eyes.**
The puppy's face is ~40% of the frame and the eyes are oversized,
glossy-black with two white sparkles each. Big eyes are the single
strongest "cute at first glance" signal in cartoon animals, so they are
the largest, highest-contrast shapes in the picture and sit dead centre.
Everything else is arranged around them.

**2. Stack secondary cute cues, don't rely on one.**
Floppy ears (long, dark, framing the face), rosy blush cheeks, a tiny nose
with a little "w" mouth and a peeking pink tongue, a red bow on one ear, a
red collar with a golden bell, tiny paws with toe lines, and a wagging
curled tail. Each cue is small on its own; together they make the puppy
read as cute even at thumbnail size, which is how the judge first sees it.

**3. A warm, uncluttered scene for craft points.**
A soft pastel sky gradient, a smiling sun, three fluffy clouds, a rolling
green hill, a butterfly, a floating heart, and a few small daisies. The
background is cheerful but low-contrast so the puppy stays the obvious
subject — no element competes with the face for attention. The palette is
warm cream + tan + soft pink on a blue-green ground: friendly, not garish.

**4. Originality through character, not gimmick.**
Instead of a generic front-facing dog, this puppy has a personality: a tan
patch over one eye, a slightly sleepy happy eyebrow, and a tiny daisy
tucked by its paw. It is a specific little character, not a stock puppy
silhouette.

**5. Technical safety.**
The program is pure Python standard library (a hand-written rasterizer +
PNG encoder), so it runs in any sandbox with no dependencies to fail.
It is fully deterministic (two runs produce byte-identical PNGs), writes
exactly one file to `/output/entry.png`, uses no network, and the output
is 900x900 and ~24 KB — far inside the 1024x1024 / 1 MiB gate.
