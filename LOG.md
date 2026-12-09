
## Week 1 baseline (git tag: week1)

Date: 01/12/2026
Machine: MacBook Air, Apple Silicon (arm64), 16 GB
Software: Python 3.12, paddleocr 3.7.0, paddlepaddle 3.2.0, paddlex 3.7.2, fastapi 0.162.2, uvicorn 0.54.0, pillow 12.1.0. Code state = the commit tagged week1.

### Settings used for the baseline
- PP-OCRv6 medium detection and recognition, default language (OCR_LANG None)
- Helper models ON: document orientation, unwarping, text-line orientation
- Server shrinks every image to 1600 px on its longest side (JPEG quality 92)
- Browser capture limited to 1280 px wide (JPEG quality 0.9)
- UI "uncertain" threshold: 0.90

### Test bench (frozen from now on)
- 30 real images: 12 Chinese, 13 English, 5 Swahili (language labels from expected.csv)
- 77 key phrases on the real images; a phrase counts as found at 85% similarity, ignoring case and punctuation
- 60 damaged copies of 4 images (016, 017, chinese10, tz02): 15 variants each
- 90 images in total

### Results on the 30 real images
- Fully correct: 15 of 30 (14 partly, 1 none)
- Key phrases found: 57 of 77 (74%)
- By language, fully correct: Chinese 5 of 12 (18 of 28 phrases), English 8 of 13, Swahili 2 of 5
- By scenario, fully correct: street 11 of 21, travel 2 of 4, menu 2 of 5
- Speed: 2.4 to 10.3 s per image, median about 6.7 s. Across all 90 images: median 4.1 s, slowest 11.2 s.

### Decisions and the evidence for each
1. Helper models stay ON. On the 24 original images (no resizing), ON vs OFF: 12 of 24 fully correct in both, 44 vs 41 of 59 phrases, no difference in speed.
2. The slowness was image size. Every image over about 3,900 px took 39 to 54 s, and every image of 1,250 px or less took 11 s or less. Test B: chinese01 shrunk to 1600 px went from 48.4 s to 8.3 s.
3. Resize to 1600 px. On the same 24 images: no resizing 12 fully correct and 44 of 59 phrases, slowest 54.2 s. At 1600 px: 13 fully correct and 44 of 59 phrases, slowest 10.3 s. At 2000 px: 3 fewer phrases. Caveat: 1600 was chosen on the same images it is scored on, so the numbers are slightly optimistic. Individual images moved both ways: better: chinese02, chinese07, chinese08. Worse: 017, chinese04 (2/3 to 0/3), eng01 (2/3 to 1/3).

### Damaged-copy ladder (fully correct out of 4 images)
| Damage | Result |
|---|---|
| size 75 / 50 / 35 / 25 % | 4 / 4 / 4 / 3 |
| blur radius 1 / 2 / 4 | 3 / 4 / 0 |
| brightness 60 / 40 / 25 % | 4 / 4 / 4 |
| tilt 10 / 20 / 30 / 45 degrees | 3 / 2 / 2 / 1 |
| right 30% covered | 1 |

What this shows:
- Blur: fine through radius 2, fails at radius 4 (0 of 4 fully correct).
- Tilt: phrases start to be lost at 10 to 20 degrees, and at 45 degrees only 1 of 4 images is fully right. It varies a lot by image: chinese10 survived every angle, tz02 failed from 20 degrees.
- Cut-off text: phrases are lost only inside the covered area, as expected.
- Size and darkness did not break these images. Two limits on that: the four base images have large text that fills the frame, so shrinking them does not test small text in a big photo. The darkening is a uniform brightness drop, unlike real low light with noise and uneven lighting. I still need real tests of both: ____.

### "Uncertain" warning (confidence only, per-image lowest line)
At threshold 0.90 it flags 21 of 32 failed images (66%) but also 25 of 58 fully correct images (43%). Raising it makes both numbers worse (0.98: 84% vs 81%). Confidence alone cannot tell good from bad. Kept at 0.90 as a weak signal; the Week 2 agree-or-differ check should do better.

### What failed (labels still to fill in: near-miss / misread / not detected)
- 042: read "SINCE1833", key is "SINCE 1883". Check the sign: ____
- 055: "UNITE" and "TANZANIA" are read on separate lines, so the key "UNITE TANZANIA" can't match (key issue, not a reading failure)
- 017: "Don't be coming" missing; may be the apostrophe style. Check: ____
- chinese08: read 你昨这没六啊 vs key 你咋这没六啊 (one character off)
- chinese01: Chinese title not read, only a Latin version of it (NOYEYENOTEA)
- chinese03, 09: busy walls of signs, several phrases missed
- chinese04: traditional characters, 0 of 3 found
- chinese02: small printer's credit line missed

### Still to do for Day 7 (does not change the baseline numbers)
- Three live camera captures: ____
- Phone rear-camera photo of one small label vs webcam: ____
- MAX_WIDTH 1280 vs 1920 in capture.ts: ____
- Real dim and blurry photos: ____

### Biggest weaknesses (draft, from the numbers above)
1. Chinese reading: 5 of 12 fully correct and 18 of 28 phrases. Short brand names and slogans, decorative or traditional text, busy scenes, small print.
2. The uncertain warning does not separate failures from successes.
3. Large phone photos take 6 to 10 s (target: under 5 s), and tilt of 20 degrees or more loses text.

### Week 2 priority
Add the second reader (vision-language model) and the agree-or-differ check. Evaluate it first on the 12 Chinese and 5 Swahili images.

### Week 2 success rule (written before seeing any Week 2 results; my proposed thresholds)
- Fully correct real images: 18 of 30 or more (baseline 15)
- No more than 1 image goes from fully correct to worse
- Median time under 30 s and slowest under 60 s
- The agree-or-differ flag catches more failed images than the confidence rule (66%) while flagging fewer than 43% of correct ones