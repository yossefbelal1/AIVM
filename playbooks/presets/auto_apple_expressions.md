# Keyframe-Free Apple Motion Expressions & Effect Recipes (`EffectCraft v0.26.0`)

Use these directly inside `set` (`--expression`) or ExtendScript `.expression = "..."`:

## 1. Smooth Exponential Glide-In (Position / Anchor)
Slides `+70px` up from below starting at `inPoint`, decelerating with pure exponential damping (no robotic overshoot):
```javascript
var t = time - inPoint;
var dur = 0.60;
var p = Math.min(Math.max(t / dur, 0), 1);
var ease = 1 - Math.pow(1 - p, 5); // Quintic Ease-Out (Apple Curve)
value + [0, 70 * (1 - ease), 0];
```

## 2. Smooth Opacity Reveal (Starts at `inPoint`, Dissolves Cleanly Before `outPoint`)
```javascript
var tIn = time - inPoint;
var tOut = outPoint - time;
var fadeIn = Math.min(Math.max(tIn / 0.35, 0), 1);
var fadeOut = Math.min(Math.max(tOut / 0.25, 0), 1);
100 * (1 - Math.pow(1 - fadeIn, 3)) * (1 - Math.pow(1 - fadeOut, 3));
```

## 3. Subtle Continuous Breath Camera Scale (Footage Hold)
Gently pushes in `+5%` over clip lifetime without setting scale keyframes:
```javascript
var prog = (time - inPoint) / Math.max(outPoint - inPoint, 0.1);
var smooth = prog * prog * (3 - 2 * prog);
value + [5 * smooth, 5 * smooth, 0];
```

## 4. PlayStation Glow + Light Sweep Spec (`EffectCraft`)
- Effect 1: `ec.stylize.glow` (`glowRadius: 20`, `glowIntensity: 0.35`, `glowThreshold: 70`)
- Effect 2: `ec.generate.cclightsweep` (`direction: 30°`, `width: 90`, `sweepIntensity: 35`, `edgeIntensity: 15`, keyframe `center` X from `-200` to `1280` over `0.65s` with `KeyframeEase(0, 80)`).
