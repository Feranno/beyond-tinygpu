"""Words for show.py: what each program does, how to read its figure, what to watch while stepping.
Numbers come from the writeup (beyond-tinygpu: capability test and investor case, Dec 4 2026)."""

T = {}

T["cancer"] = dict(
  title="Flag malignant tumours",
  problem="""A doctor takes a needle biopsy of a breast lump. A lab measures 30 things about the cells under a microscope:
how big the nuclei are, how rough their edges are, how uneven their shapes are, and so on. The question is: <b>benign or malignant?</b>
This program answers it for 169 patients the model never saw while it was being trained.""",
  data="""569 real biopsies from the <b>Wisconsin breast cancer dataset</b>, a standard public dataset. The first 400 were used to
learn 30 weights (one per measurement) on a laptop. The last 169 are the test, and they're what the GPU scores.""",
  gpu="""<b>One thread per patient.</b> 169 patients means 169 threads; the dispatcher packs them into blocks of 4, and the two cores take
blocks in turn. Every thread runs the <i>same</i> program: multiply each of its patient's 30 measurements by the matching weight and add
them up. Only the patient differs, and that comes from <code>%blockIdx</code> and <code>%threadIdx</code> (lines 0–1).
A total above 0 means "flag as malignant". This is logistic regression without the final squashing curve, which isn't needed to decide which side of 0 you're on.""",
  steps=[("0–1", "Each thread works out its patient number i = blockIdx × blockDim + threadIdx. Watch the four columns: they get different numbers from the same two instructions."),
         ("13", "<code>LDR R4, R3</code> loads one measurement. The four threads load four <i>different</i> values (four patients)."),
         ("14", "<code>LDR R8, R6</code> loads the weight. All four threads load the <i>same</i> value: every patient is scored with the same weights."),
         ("15–16", "Multiply, then add to the running total in R7. This pair is the whole idea of the program."),
         ("19–20", "<code>CMP</code> and <code>BRn</code> loop back until all 30 measurements are done. All threads loop the same number of times, so they never disagree about where to go next.")],
  result="""166 of 169 right (98%). It caught <b>all 39 cancers</b> and raised 3 false alarms. Always guessing "benign" would score 77%, so 98% is a real signal.""",
  figure="""Each dot is one test patient. Grey dots (bottom row) were really benign, blue dots (top row) were really malignant.
The horizontal position is the score the GPU computed. The black line at 0 is the decision: right of it is flagged as malignant.""",
  notice=["<b>No blue dot is left of the line.</b> That's the \"all 39 cancers caught\" result: no missed cancer.",
          "<b>Three grey dots sit just right of the line</b> (near 0.1, 0.5 and 0.9). Those are the 3 false alarms: benign tumours flagged for a closer look.",
          "<b>The two groups barely overlap</b>, and only near 0. Most patients are far from the line, so small rounding differences wouldn't change their answer.",
          "<b>One malignant case scored about 26</b>, far beyond the rest. Extreme measurements push the weighted sum a long way."],
  limits="""This is a well-known, easy dataset. 98% here is <b>not</b> evidence for medical use. What it does show: the GPU does the
arithmetic of a real classifier correctly, on 169 patients at once, matching the software model word for word.""")

T["spikes"] = dict(
  title="Detect neurons firing",
  problem="""A brain implant has electrodes sitting next to neurons. When a neuron fires, the voltage on a nearby electrode makes a sharp
dip and recovery about 1 millisecond long: a <b>spike</b>. Everything else on the wire is noise. Implants record far more than they
can send by radio, so finding the spikes <i>on the implant</i> and sending only "electrode 7 fired at 12.3 ms" saves most of the
data. This is the program the report suggests leading with.""",
  data="""Synthetic recordings: 32 electrodes, 20,000 samples a second, with spikes planted at known times so the right answer is known.
Then five <i>fresh</i> recordings at four noise levels to test it fairly. <b>No real brain data yet.</b>""",
  gpu="""<b>One thread per electrode.</b> Each thread walks along its own electrode's samples. For each sample it computes the signal
energy x<sub>n</sub>² − x<sub>n−1</sub> × x<sub>n+1</sub> (the "nonlinear energy operator"), which is large where the signal changes
sharply and small on smooth noise. If the energy rises past 18 times that electrode's median energy, it writes a spike flag to memory.""",
  steps=[("10–16", "Each thread loads its electrode's threshold and its first three samples (x<sub>n−1</sub>, x<sub>n</sub>, x<sub>n+1</sub>)."),
         ("26–28", "The energy: <code>MUL R7, R9, R9</code> is x<sub>n</sub>², <code>MUL R4, R8, R12</code> is x<sub>n−1</sub>·x<sub>n+1</sub>, and <code>SUB</code> takes the difference. Watch the four threads produce four different energies."),
         ("29–34", "Compares the energy with the threshold using arithmetic (the chip has no \"if\" that threads can take separately), then <code>STR</code> writes this sample's flag."),
         ("35–39", "Shifts the three-sample window along by one and loops with <code>BRn 24</code>.")],
  result="""On the main recording it found all 197 spikes, but reported 16 of them twice. On five fresh recordings it found 414 of 414
(99–100%) with 5 false alarms. With four times the noise it found only 39%. At a 50 MHz clock, 2 cores keep up with 119 electrodes in real time.""",
  figure="""<b>Left:</b> 30 ms of one electrode. The grey line is the raw signal; each blue triangle is a sample where the GPU reported a spike.
<b>Middle:</b> on fresh recordings, the percentage of spikes found as noise rises. <b>Right:</b> false alarms as noise rises.""",
  notice=["<b>Every sharp downward dip (to about −140) has a triangle above it.</b> Those are the real spikes; the GPU caught each one.",
          "<b>Near 20 ms there are two triangles almost on top of each other.</b> That's one spike reported twice, the double-counting the report mentions. A real system would merge reports closer than about 1 ms.",
          "<b>The middle panel falls from 100% to 39%</b> as the noise level goes from 12 to 48. Spikes get buried, and a fixed threshold stops seeing them.",
          "<b>The right panel jumps between noise 24 and 36</b> (from 7 to 50 false alarms): past that point noise alone crosses the threshold. The method, not the chip, is the weak point here."],
  limits="""Synthetic data only, and the threshold was retuned once after the first try gave 52 false alarms. That's why the fresh
recordings are the fair test. The next real test is published recordings from real implants.""")

T["digits"] = dict(
  title="Read handwritten digits",
  problem="""Recognise a handwritten digit, 0 to 9, from a tiny 8 × 8 greyscale scan. This is the "hello world" of neural networks, run
here entirely on your GPU: the scan goes in, a digit comes out, and nothing leaves the chip.""",
  data="""1,797 real scans from the <b>UCI handwritten digits</b> set (scikit-learn's <code>load_digits</code>). A small network was trained
on the first 1,400 on a laptop; the GPU reads the next 200, which the network never saw.""",
  gpu="""<b>One thread per image.</b> The network has 64 inputs (one per pixel), 16 hidden units and 10 outputs. For each hidden unit a
thread multiplies all 64 pixels by that unit's weights and adds them up: 64 × 16 multiply-adds, then 16 × 10 more for the outputs.
The biggest output is the answer. The weights were rounded to whole numbers, because the chip has no fractions.""",
  steps=[("0–14", "Each thread finds where its own image and its own output slots live in memory."),
         ("22–29", "The inner loop: load a pixel (<code>LDR R4, R10</code>), load a weight (<code>LDR R11, R7</code>), multiply, add to R8. Four threads, four different images, the same weights."),
         ("30–36", "Adds the bias, adjusts the total with arithmetic in place of a max instruction (the hidden unit's activation), and stores the hidden value."),
         ("37–39", "Moves to the next of the 16 hidden units.")],
  result="""180 of 200 right (90%; 95% range 85–93%), the <b>same score as the unrounded network</b>, so rounding to whole numbers cost nothing.
Guessing would get 10%. At 50 MHz that's about 3,660 images a second.""",
  figure="""<b>Top row:</b> ten digits it read correctly, with its answer above each. <b>Bottom two rows (orange frames):</b> all 20 it got wrong,
labelled "what it said, not what it was".""",
  notice=["<b>Seven of the 20 mistakes are 1s</b> read as 9 or 3. Look at them: these 1s have a flag at the top and a thick stroke, which in 8 × 8 pixels looks a lot like a 9.",
          "<b>Several mistakes are genuinely ambiguous</b>, like the \"6, not 0\" in the last row, which is a squashed oval. A person might hesitate too.",
          "<b>The correct ones are clean and centred.</b> The network has learned shapes, not memorised pictures: none of these 200 were in its training set.",
          "The report's conclusion: <b>a better network would help more than a better chip.</b> The chip's arithmetic is exact; the errors are the model's."],
  limits="""A tiny network on tiny images. It shows the GPU can run a real neural network correctly; it says nothing about speed on large models.""")

T["crispr"] = dict(
  title="Find CRISPR off-target sites",
  problem="""CRISPR edits DNA by sending a 20-letter "guide" to find a matching stretch and cut there. The danger is places that
<i>almost</i> match: the cutter may cut there too, by mistake. Before using a guide, you scan the genome for every position that
differs from it by only a few letters.""",
  data="""4,000 positions of random DNA (A, C, G, T). Six copies of a 20-letter guide were planted in it, with 0, 1, 2, 3, 3 and 1 letters changed.
The right answer is known: exactly those six.""",
  gpu="""<b>One thread per position.</b> Thread <i>p</i> compares the 20 letters starting at position <i>p</i> with the guide and counts how many differ.
All 4,000 positions are independent, which is exactly what a GPU is for. Report any position with 3 or fewer differences.""",
  steps=[("0–5", "Each thread works out which DNA position it owns."),
         ("11–12", "Loads one DNA letter and the matching guide letter."),
         ("13–16", "Turns \"same or different\" into 0 or 1 with arithmetic: subtract the letter codes, square, add 8, divide by 9. Same letters give 0; any different pair gives at least 1. The chip has no \"not equal\" that threads can use separately, so this trick replaces it."),
         ("17", "<code>ADD R5, R5, R8</code> adds 0 or 1 to this position's mismatch count."),
         ("20–21", "Loops 20 times, once per letter, then <code>STR</code> (line 25) writes the count.")],
  result="""It found <b>all 6 planted sites and nothing else</b>. The closest random position differed by 7 letters, far above the cut-off of 3. About 158,000 positions a second at 50 MHz.""",
  figure="""Every one of the 4,000 positions is a dot. Height = how many of the 20 letters differ from the guide. The black line is the cut-off: below it gets reported.""",
  notice=["<b>The six blue dots sit below the line</b>, at heights 0, 1, 2, 3, 3 and 1: exactly the mutations planted. The GPU counted them all correctly.",
          "<b>The grey cloud sits around 15</b>, because random DNA matches a given letter one time in four, so about 15 of 20 differ.",
          "<b>The lowest grey dot is at 7</b>, near position 2,800. There is a wide, empty gap between 4 and 7, so the answer isn't borderline.",
          "This is the same computation real off-target tools run on billions of positions; here it's 4,000."],
  limits="""Real cuts also need a short marker sequence (the PAM) next to the site, which this ignores. Random DNA isn't a real genome.""")

T["options"] = dict(
  title="Price a stock option",
  problem="""What is the fair price today of the right to buy a $100 stock for $105 in one year? The answer depends on how the stock
might move. The <b>Monte Carlo</b> method simulates thousands of possible futures, works out the payoff in each, and averages them.
This tests something the other programs don't: <b>randomness</b>, and getting a statistically correct answer from it.""",
  data="""Stock $100, strike $105, 1 year, 4% interest, 30% volatility. For these numbers the exact answer is known from the Black–Scholes formula: <b>$11.63</b>.""",
  gpu="""<b>One thread per random price path.</b> Each thread starts from its own random seed, then 32 times moves the price up or down by a random
amount. At the end, the payoff is max(price − $105, 0). The host averages the 4,000 payoffs.""",
  steps=[("0–5", "Each thread loads its own random seed. The four threads start from four different numbers."),
         ("19–21", "A random number generator step: multiply, add, divide. This makes the next random number from the last one, entirely in integer arithmetic."),
         ("24–33", "Turns the random number into a price move and applies it: <code>MUL R3, R3, R10</code> then <code>DIV R3, R3, R5</code>. Watch the four prices drift apart."),
         ("34–37", "Counts down from 32 and loops with <code>BRzp 19</code>.")],
  result="""$11.48 from 4,000 paths, with a 95% range of $10.85–12.11. The exact answer, $11.63, is inside that range. About 59,000 paths a second.""",
  figure="""The blue line is the running average as paths are added (from 50 up to 4,000). The pale band is the 95% confidence range. The black line is the exact $11.63.""",
  notice=["<b>The first few hundred paths swing wildly</b> (from about $7 to $12). A few lucky or unlucky paths move a small average a lot.",
          "<b>The band narrows as paths are added.</b> To halve its width you need four times as many paths; that's the basic cost of Monte Carlo.",
          "<b>The black exact line stays inside the band the whole way</b> after the first few hundred paths. The GPU's randomness and arithmetic are behaving correctly.",
          "<b>The final $11.48 is 15 cents low</b>, well within the range. That's chance, not a bug."],
  limits="""A textbook option with a known answer, chosen precisely so the result can be checked. More paths would narrow the range.""")

T["edges"] = dict(
  title="Find edges in a photo",
  problem="""Find the outlines in a picture: the places where brightness changes sharply. Edge detection is the first step of a lot of
computer vision, and it's the classic GPU job: every pixel does the same small sum, and they don't depend on each other.""",
  data="""A real photo of a lakeside pagoda (danielbuechele on Flickr, CC BY 2.0), shrunk to 120 × 80 grey pixels.""",
  gpu="""<b>One thread per pixel</b>: 9,204 threads (the border pixels are skipped because they lack neighbours). Each thread loads the 8 pixels
around its own and applies the <b>Sobel</b> filter: brightness on the right minus brightness on the left, and below minus above. A big
difference either way means an edge.""",
  steps=[("0–9", "Each thread turns its number into a row and column: divide by the row width (118) for the row, and the remainder is the column."),
         ("13–40", "A run of <code>LDR</code>, <code>ADD</code> and <code>SUB</code>: the thread loads its neighbours one by one and adds or subtracts each (twice for the ones directly beside it). Watch R6 and R7, the horizontal and vertical differences, build up."),
         ("end", "Combines the two differences and stores the edge strength.")],
  result="""All 9,204 pixels match the software model exactly. About 59 photos of this size a second at 50 MHz.""",
  figure="""<b>Left:</b> the input photo. <b>Right:</b> the GPU's output, drawn so that strong edges are dark.""",
  notice=["<b>The pagoda's outline and each tier of its roof</b> are traced as thick dark lines: sharp changes from dark roof to bright sky.",
          "<b>The far shore and the boat</b> on the right show up as thin lines, because the change there is gentle.",
          "<b>The trees at the bottom turn into speckle</b>: lots of small light and dark leaves means lots of small edges.",
          "<b>The sky is nearly white</b> (no edges), apart from faint streaks from the photo's gradients and compression."],
  limits="""There's no single right answer for "edges", so the check is an exact pixel-for-pixel match with the method, not a score.""")

T["heat"] = dict(
  title="Simulate heat spreading",
  problem="""How does heat spread from two hot spots on a chip? A standard way is to split the surface into a grid and repeatedly set each
cell to the average of its four neighbours. Run that enough times and heat flows from hot to cold. Weather, fluid flow and physics codes are built from steps like this.""",
  data="""A 48 × 48 grid, all at 300 K (27 °C), with two hot spots at 380 K and 360 K.""",
  gpu="""<b>One thread per cell</b> (2,116 interior cells). Each thread loads its four neighbours, adds them, and divides by 4. The host starts the GPU
<b>12 times</b>, one launch per time step, because every cell must finish step <i>n</i> before any cell starts step <i>n</i>+1. Launches are the only "wait for everyone" this chip has.""",
  steps=[("0–8", "Each thread finds its cell's row and column in the grid."),
         ("12–24", "Four loads (left, right, above, below), each added into R5."),
         ("25–26", "<code>DIV R5, R5, R3</code> with R3 = 4: the average."),
         ("27–30", "Stores the new temperature in the output grid, then <code>RET</code>.")],
  result="""Every cell matches the software model after all 12 steps. The hottest cell cooled from 380 K to 355 K.""",
  figure="""<b>Left:</b> the grid at the start. <b>Right:</b> after 12 steps. Colour is temperature: white is 300 K, darkest blue is 380 K.""",
  notice=["<b>The sharp-edged rectangles have become soft round blobs.</b> Heat moves the same in every direction, so corners round off first.",
          "<b>The upper spot is still darker</b> than the lower one: it started hotter (380 K against 360 K) and has cooled to about 355 K.",
          "<b>The lower spot was a thin strip</b> and has spread into a wider, paler oval: a thin shape loses heat faster because more of it is next to cold cells.",
          "<b>The blobs haven't touched yet.</b> After 12 small steps, heat has travelled only a few cells."],
  limits="""The steps aren't tied to real seconds or materials; this shows the pattern of heat flow, not a calibrated simulation.""")

T["mandelbrot"] = dict(
  title="Draw the Mandelbrot fractal",
  problem="""For every point c on a grid, start at z = 0 and repeat z → z² + c. Some points stay small forever; others blow up. Colouring each
point by how long it stays small draws the Mandelbrot set. It's a classic GPU demo because every pixel is independent and needs many multiplications.""",
  data="""None: each of the 3,456 pixels (72 × 48) is its own starting number c.""",
  gpu="""<b>One thread per pixel.</b> Each thread repeats z² + c up to 24 times and counts the rounds before z gets big. The chip only has whole numbers,
so fractions are stored scaled up (fixed point): every multiply is followed by a divide to scale back.""",
  steps=[("0–12", "Each thread turns its number into a row and column and loads its own c (real part and imaginary part)."),
         ("25–29", "z²: <code>MUL R2, R6, R6</code> (real²), <code>MUL R3, R7, R7</code> (imaginary²), and the cross term. Watch four pixels' z values diverge."),
         ("30–36", "Checks whether |z|² has passed 4, using arithmetic rather than a branch, and adds to the round count."),
         ("37–39", "Scales back down (<code>DIV</code>) and adds c, then loops.")],
  result="""Every pixel matches the software model. About 19 images a second at 50 MHz.""",
  figure="""The GPU's output, 72 × 48 pixels. Dark blue pixels stayed small for all 24 rounds (inside the set); lighter pixels escaped sooner.""",
  notice=["<b>The familiar shape</b>: a big round body on the right, a smaller bulb on its left, and a thin spike to the far left along the middle line.",
          "<b>The edge is jagged and speckled</b> with mid-blue pixels. Points near the boundary take many rounds to decide, and at 72 × 48 the detail is coarse.",
          "<b>The image is symmetric top to bottom</b>, as the real set is. Any asymmetry would point to an arithmetic bug.",
          "<b>Every pixel ran all 24 rounds</b>, even the ones that escaped at round 2, because threads in a block can't stop separately on this chip. That's the cost of having no branch divergence."],
  limits="""Low resolution and only 24 rounds. It's a correctness and throughput demo, not a fractal renderer.""")

T["xtea"] = dict(
  title="Encrypt data (XTEA)",
  problem="""XTEA is a small, published encryption algorithm. Encrypting a known input with a known key must give a known output, published as a test
value. That makes it a sharp outside check: if one bit of arithmetic is wrong anywhere, the output is completely different.""",
  data="""64 bytes (8 blocks of 8 bytes), including XTEA's published test input <code>41424344 45464748</code>.""",
  gpu="""<b>One thread per 8-byte block.</b> XTEA is built from shifts, adds and <b>XOR</b>, but this chip has no XOR instruction. So the program builds
XOR one bit at a time from what it does have: divide by 2 to get the next bit of each number, subtract the two bits and square (1 if they differ, 0 if they're the same),
then multiply by the bit's place value and add it in. That's 32 trips round a loop for every XOR.""",
  steps=[("7–10", "Loads this thread's two 32-bit halves of the block."),
         ("18–21", "<code>DIV R0, R4, R10</code> and the lines after it peel off the lowest bit of one number (divide by 2; the remainder is the bit)."),
         ("28–31", "<code>SUB</code> then <code>MUL R10, R10, R10</code>: (bit a − bit b)² is 1 exactly when the bits differ. That's one bit of XOR, then it's added in at its place value."),
         ("32–34", "Doubles the place value and loops with <code>BRp 18</code>: 32 times per XOR. This loop is why it's so slow.")],
  result="""<code>41424344 45464748</code> became <code>497df3d0 72612cb5</code>, <b>exactly the published value</b>. The other 7 blocks match the software model.
It takes 710,853 clocks. The report's experiment of adding a real XOR instruction cut that to 11,973: <b>59× faster</b>.""",
  figure=None, notice=[],
  limits="""Far too slow to use as it stands. It shows the chip can do exact 32-bit bit-level work, and makes the case for an XOR instruction.""")

# What ONE thread does, written as Python. The assembly does exactly this, with
# whole numbers only and no if/else per thread (choices are made with arithmetic).
# `check` is the reference model from workloads.py that the GPU's output is compared with.
ALGO = {
"cancer": ('''def thread(i):                      # i = blockIdx * blockDim + threadIdx: this patient
    score = BIAS
    for k in range(30):              # 30 measurements per patient
        score += mem[PATIENTS + 30*i + k] * mem[WEIGHTS + k]
    mem[OUT + i] = 1 if score > 0 else 0     # done with a divide by 2**31, not an if''',
 '''model = (Q @ W + B > 0)       # Q: patients x 30 measurements, W: 30 weights'''),
"spikes": ('''def thread(e):                      # e = this electrode
    x = mem[SIGNAL + e*600 : SIGNAL + e*600 + 600]   # 600 samples
    threshold = mem[THRESH + e]      # 18 x median energy, set from a separate recording
    was_above = False
    for n in range(1, 599):
        energy = x[n]*x[n] - x[n-1]*x[n+1]     # nonlinear energy operator
        above = energy > threshold
        mem[FLAGS + e*600 + n] = above and not was_above   # report the rising edge only
        was_above = above''',
 '''psi = x[:,1:-1]**2 - x[:,:-2]*x[:,2:];  flag = rising edges of (psi > thr)'''),
"digits": ('''def thread(i):                      # i = this image (64 pixels, values 0-16)
    pixels = mem[IMAGES + 64*i : IMAGES + 64*i + 64]
    hidden = []
    for h in range(16):              # layer 1: 64 -> 16
        s = B1[h] + sum(pixels[k] * W1[h][k] for k in range(64))
        hidden.append(max(s, 0))     # ReLU, done with arithmetic (no max instruction)
    scores = [B2[d] + sum(hidden[h] * W2[d][h] for h in range(16)) for d in range(10)]
    mem[OUT + i] = scores.index(max(scores))   # the digit with the biggest score''',
 '''h = max(X @ W1.T + B1, 0);  model = (h @ W2.T + B2).argmax(1)'''),
"crispr": ('''def thread(p):                      # p = this DNA position
    mismatches = 0
    for k in range(20):              # 20 letters of the guide, coded 0..3
        d = dna[p + k] - guide[k]    # -3 .. 3
        mismatches += (d*d + 8) // 9 # 0 if same letter, 1 if different (no "!=" per thread)
    mem[OUT + p] = mismatches        # the host reports positions with 3 or fewer''',
 '''model = (sliding_window_view(dna, 20)[:4000] != guide).sum(1)'''),
"options": ('''def thread(i):                      # i = this random price path
    seed  = mem[SEEDS + i]
    price = 100 * 512                # $100 in fixed point (x512)
    for step in range(32):
        seed = (seed * 1664525 + 1013904223) % 2**32    # next random number
        up = (seed // 65536) < P_UP                     # up with risk-neutral probability
        price = price * (U if up else D) // 8192        # U, D = e^(+-vol*sqrt(dt)) x 8192
    mem[OUT + i] = max(price - 105 * 512, 0)            # payoff; the host averages all 4,000''',
 '''exact = Black-Scholes binomial sum = $11.63;  GPU estimate = mean(payoffs) x discount'''),
"edges": ('''def thread(i):                      # i = this pixel (border skipped)
    r, c = divmod(i, 118); r += 1; c += 1
    g = lambda dr, dc: img[(r+dr)*120 + (c+dc)]
    gx = (g(-1,1) + 2*g(0,1) + g(1,1)) - (g(-1,-1) + 2*g(0,-1) + g(1,-1))   # right minus left
    gy = (g(1,-1) + 2*g(1,0) + g(1,1)) - (g(-1,-1) + 2*g(-1,0) + g(-1,1))   # below minus above
    mem[OUT + i] = min(abs(gx) + abs(gy), 255)          # Sobel edge strength''',
 '''model = minimum(abs(gx) + abs(gy), 255)   # same sums on the whole image with numpy'''),
"heat": ('''def thread(i):                      # i = this interior cell of the 48 x 48 grid
    r, c = divmod(i, 46); r += 1; c += 1
    t = grid[(r-1)*48 + c] + grid[(r+1)*48 + c] + grid[r*48 + c-1] + grid[r*48 + c+1]
    new[r*48 + c] = t // 4           # average of the four neighbours

for step in range(12):               # the host launches the GPU once per step,
    launch(thread, 46*46)            # so every cell finishes step n before step n+1
    grid, new = new, grid''',
 '''ref[1:-1,1:-1] = (ref[:-2,1:-1] + ref[2:,1:-1] + ref[1:-1,:-2] + ref[1:-1,2:]) // 4, 12 times'''),
"mandelbrot": ('''def thread(i):                      # i = this pixel of a 72 x 48 image
    cr, ci = C_REAL[i % 72], C_IMAG[i // 72]   # fixed point: 4096 means 1.0
    zr = zi = 0; alive = 1; count = 0
    for _ in range(24):              # always 24 rounds: threads can't stop on their own
        a, b, c = zr*zr, zi*zi, zr*zi
        alive *= (a + b < 4 * 4096*4096)        # 0 once |z| > 2, and it stays 0
        count += alive
        zr, zi = ((a - b)//4096 + cr) * alive, (2*c//4096 + ci) * alive   # z = z^2 + c
    mem[OUT + i] = count''',
 '''the same loop on all 3,456 pixels at once with numpy'''),
"xtea": ('''def xor(a, b):                      # the chip has no XOR, so build it bit by bit
    out, place = 0, 1
    for _ in range(32):
        bit_a, a = a % 2, a // 2
        bit_b, b = b % 2, b // 2
        out += (bit_a - bit_b)**2 * place    # 1 exactly when the bits differ
        place *= 2
    return out

def thread(i):                      # i = this 8-byte block
    v0, v1 = mem[IN + 2*i], mem[IN + 2*i + 1]
    s = 0
    for _ in range(32):              # 32 XTEA rounds, each with two half-rounds
        v0 = (v0 + xor(xor(v1*16 % 2**32, v1 // 32) + v1, s + KEY[s & 3])) % 2**32
        s = (s + 0x9E3779B9) % 2**32
        v1 = (v1 + xor(xor(v0*16 % 2**32, v0 // 32) + v0, s + KEY[s >> 11 & 3])) % 2**32
    mem[OUT + 2*i], mem[OUT + 2*i + 1] = v0, v1''',
 '''assert xtea(0x41424344, 0x45464748) == (0x497df3d0, 0x72612cb5)   # published test vector'''),
}
for k, (code, check) in ALGO.items():
    T[k]["algo"], T[k]["check"] = code, check

# Foundational sources: where each idea comes from, best first. (title, who and when, link, why read it)
KARPATHY = ("Neural Networks: Zero to Hero", "Andrej Karpathy, video course", "https://karpathy.ai/zero-to-hero.html",
            "Builds a neural network from a single neuron up, in plain Python. The first lecture (micrograd) is exactly the multiply-and-add each thread here does.")
TINYGPU = ("tiny-gpu", "Adam Majmudar, 2024", "https://github.com/adam-maj/tiny-gpu",
           "The GPU design this one extends: same instruction set, same one-thread-per-item model.")
SOURCES = {
"cancer": [KARPATHY,
  ("Breast Cancer Wisconsin (Diagnostic) dataset", "Wolberg, Mangasarian, Street and Street, UCI, 1993", "https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic",
   "The 569 biopsies and the 30 measurements used here."),
  ("Nuclear feature extraction for breast tumor diagnosis", "Street, Wolberg and Mangasarian, SPIE, 1993", "https://doi.org/10.1117/12.148698",
   "The paper that defined those 30 measurements and showed a linear separator works."),
  ("CS229 lecture notes: logistic regression", "Andrew Ng and Tengyu Ma, Stanford", "https://cs229.stanford.edu/main_notes.pdf",
   "The maths behind the weighted sum and why its sign is the decision.")],
"spikes": [
  ("On a simple algorithm to calculate the 'energy' of a signal", "J. F. Kaiser, ICASSP, 1990", "https://doi.org/10.1109/ICASSP.1990.115702",
   "Introduces the energy operator x[n]² − x[n−1]·x[n+1] used by every thread."),
  ("A new interpretation of nonlinear energy operator and its efficacy in spike detection", "Mukhopadhyay and Ray, IEEE Trans. Biomed. Eng., 1998", "https://doi.org/10.1109/10.661154",
   "Shows why that operator is well suited to finding neural spikes in noise."),
  ("Unsupervised spike detection and sorting with wavelets and superparamagnetic clustering", "Quiroga, Nadasdy and Ben-Shaul, Neural Computation, 2004", "https://doi.org/10.1162/089976604774201631",
   "The standard median-based noise threshold, and the next step after detection: sorting spikes by neuron.")],
"digits": [KARPATHY,
  ("Optical Recognition of Handwritten Digits dataset", "Alpaydin and Kaynak, UCI, 1998", "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits",
   "The 8 × 8 scans used here."),
  ("CS229 lecture notes: neural networks", "Andrew Ng and Tengyu Ma, Stanford", "https://cs229.stanford.edu/main_notes.pdf",
   "Layers, ReLU and argmax, written out as maths.")],
"crispr": [
  ("DNA targeting specificity of RNA-guided Cas9 nucleases", "Hsu et al., Nature Biotechnology, 2013", "https://doi.org/10.1038/nbt.2647",
   "Measured how many mismatches Cas9 tolerates: why \"3 or fewer\" is the line to search for."),
  ("Cas-OFFinder", "Bae, Park and Kim, Bioinformatics, 2014", "https://doi.org/10.1093/bioinformatics/btu048",
   "The standard off-target search tool, and it runs on GPUs: one thread per genome position, as here.")],
"options": [
  ("The pricing of options and corporate liabilities", "Black and Scholes, Journal of Political Economy, 1973", "https://doi.org/10.1086/260062",
   "The exact price this program is checked against comes from this model."),
  ("Option pricing: a simplified approach", "Cox, Ross and Rubinstein, Journal of Financial Economics, 1979", "https://doi.org/10.1016/0304-405X(79)90015-1",
   "The up-or-down price steps each thread takes are this binomial model."),
  ("Options: a Monte Carlo approach", "P. Boyle, Journal of Financial Economics, 1977", "https://doi.org/10.1016/0304-405X(77)90005-8",
   "The first paper to price options by averaging random simulated paths.")],
"edges": [
  ("A computational approach to edge detection", "J. Canny, IEEE PAMI, 1986", "https://doi.org/10.1109/TPAMI.1986.4767851",
   "The foundational paper on what a good edge detector must do; Sobel is its first step."),
  ("Digital Image Processing", "Gonzalez and Woods, textbook (Pearson)", "https://www.imageprocessingplace.com/",
   "The standard textbook treatment of the Sobel filter and image gradients.")],
"heat": [
  ("Finite Difference Methods for Ordinary and Partial Differential Equations", "R. J. LeVeque, SIAM, 2007", "https://doi.org/10.1137/1.9780898717839",
   "Why averaging the four neighbours is a step of the heat equation, and when it's stable.")],
"mandelbrot": [
  ("Fractal aspects of the iteration of z → λz(1 − z) for complex λ and z", "B. Mandelbrot, Annals of the NY Academy of Sciences, 1980", "https://doi.org/10.1111/j.1749-6632.1980.tb29690.x",
   "The paper that first drew the set."),
  ("The Beauty of Fractals", "Peitgen and Richter, Springer, 1986", "https://link.springer.com/book/10.1007/978-3-642-61717-1",
   "The escape-time colouring used here, explained with pictures.")],
"xtea": [
  ("TEA, a tiny encryption algorithm", "Wheeler and Needham, Fast Software Encryption, 1994", "https://doi.org/10.1007/3-540-60590-8_29",
   "The original cipher."),
  ("Tea extensions (XTEA)", "Needham and Wheeler, Cambridge Computer Laboratory, 1997", "https://www.cix.co.uk/~klockstone/xtea.pdf",
   "The corrected version this program runs, and its test vector.")],
}
for k, v in SOURCES.items():
    T[k]["sources"] = v + [TINYGPU]
