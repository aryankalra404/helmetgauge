# The idea

Every helmet counts. Police work hard on helmet safety, and a helmet count for each road would show them where a drive helps most.
It would also show if the drive worked, which is hard to tell from fines alone.

HelmetGauge uses cameras a city already has, plus a small human check:

1. **Find.** The computer counts everyone. A person checks a small random sample. The two are joined so that the
   computer's mistakes are cancelled out, and the answer comes with an honest error range.
2. **Act.** Places are ranked by how many riders without helmets pass, how sure we are, and how much a drive could help.
   It also picks similar places to leave alone, as a comparison.
3. **Prove.** Count again after the drive, compare with the untouched places, and answer: rose, fell, or too small to tell.

It reads no number plates, names nobody and fines nobody.

**What is new:** not helmet detection, and not automatic helmet counting (Siebert and Lin 2020 did that). New is joining
the count, the human check, the choice of place and the proof into one tool that says "not sure" when it is not sure.
