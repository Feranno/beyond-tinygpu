# The walkthrough: page/ is the step-through, everything else makes its assets.
#   make serve      open it at http://localhost:8804 (fetch fetches the five layout images first)
#   make fetch      download the layout images from the hosted copy, instead of rendering them
#   make run        re-record all six ball designs, and the warp sweep modules G1, G2 and G6 compare, on rtl/, and rebuild their run files and G3's Mandelbrot counts
#   make limits     re-run the tumour classifier sweep module G7 quotes on rtl/ and rewrite page/assets/run_limits.json
#   make layout     rebuild every layout asset from the GDS (needs BUILDS, see layout/common.py)
PY ?= python3
SITE = https://feranno.github.io/projects/beyond-tinygpu/step/assets
IMAGES = die-0.jpg die-1.jpg die-tiny.jpg hires.jpg hires2.jpg

.PHONY: serve fetch run limits layout

serve: $(addprefix page/assets/,$(IMAGES))
	$(PY) -m http.server 8804 -d page

page/assets/%.jpg:
	curl -fsSL -o $@ $(SITE)/$*.jpg

fetch: $(addprefix page/assets/,$(IMAGES))

run:
	$(MAKE) -C trace
	$(MAKE) -C trace sweep
	$(PY) prep_run.py

limits:
	$(PY) limits.py

layout:
	cd layout && $(PY) map.py two-warps main && $(PY) cells.py && $(PY) section.py && $(PY) parts.py && $(PY) render.py
