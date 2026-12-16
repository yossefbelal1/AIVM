// Automotive Spare Parts, Oils & Suspension — EffectCraft Motion & 2026 HyperFrames Parity Library (v2.0 Verified)
// Verified on EffectCraft 0.26.0 CLI (--gpu): Apple HIG Springs, Rounded Liquid Glass 2026,
// Bento 3-Col (Sub-480p safe), Photo Beat-Burst (Rounded Vector Alpha Matte), Circle Match Cut,
// Speed Ramp, Beat Glitch + Chromatic Hit, RVM Luma Matte, and Dark Finale Brand Lock.

var AUTO_PALETTE = {
  DARK: [0.071, 0.078, 0.090],       // #121417 Obsidian Steel
  GUNMETAL: [0.169, 0.180, 0.200],   // #2B2E33 Anthracite Gunmetal (Sign Base)
  AMBER: [0.910, 0.243, 0.118],      // #E83E1E Express Orange-Red (Sign Brand)
  CALIPER: [0.961, 0.620, 0.043],    // #F59E0B Motor Oil Amber
  TITANIUM: [0.898, 0.906, 0.922],   // #E5E7EB Titanium Silver
  WHITE: [1.0, 1.0, 1.0],
  // Compatibility aliases
  BURGUNDY: [0.169, 0.180, 0.200],
  CRIMSON: [0.910, 0.243, 0.118],
  ROSE: [0.961, 0.620, 0.043],
  CREAM: [0.898, 0.906, 0.922]
};
var RP_PALETTE = AUTO_PALETTE;

var RP_OVERSHOOT_EXPR =
  "amp=0.045;freq=2.6;decay=5.2;n=0;" +
  "if(numKeys>0){n=nearestKey(time).index;if(key(n).time>time)n--;}" +
  "if(n==0)t=0;else t=time-key(n).time;" +
  "if(n>0&&t<1){v=velocityAtTime(key(n).time-thisComp.frameDuration/10);" +
  "value+v*amp*Math.sin(freq*t*2*Math.PI)/Math.exp(decay*t);}else value;";

function rpEaseKey(prop, keyIdx, inflOut, inflIn) {
  try {
    var io = (typeof inflOut === "number") ? inflOut : 22;
    var ii = (typeof inflIn === "number") ? inflIn : 88;
    var dims = 1;
    var v = prop.keyValue(keyIdx);
    if (v instanceof Array) dims = v.length;
    var inArr = [], outArr = [];
    for (var i = 0; i < dims; i++) {
      inArr.push(new KeyframeEase(0, ii));
      outArr.push(new KeyframeEase(0, io));
    }
    prop.setTemporalEaseAtKey(keyIdx, inArr, outArr);
  } catch (e) {
    try { prop.setInterpolationTypeAtKey(keyIdx, KeyframeInterpolationType.BEZIER); } catch (e2) {}
  }
}

function rpFitScale(item, compW, compH) {
  var w = item.width || compW, h = item.height || compH;
  var s = Math.max(compW / w, compH / h) * 100.0;
  return [s, s];
}

function rpAddClip(comp, impFn, name, path, inT, outT, startOffset, is3D) {
  var item = impFn(path);
  var L = comp.layers.add(item);
  L.name = name;
  L.startTime = inT - (startOffset || 0);
  L.inPoint = inT;
  L.outPoint = outT;
  L.motionBlur = true;
  if (is3D) L.threeDLayer = true;
  var s = rpFitScale(item, comp.width, compH = comp.height);
  L.property("Position").setValue(is3D ? [comp.width / 2, comp.height / 2, 0] : [comp.width / 2, comp.height / 2]);
  L.property("Scale").setValue(is3D ? [s[0], s[1], s[0]] : s);
  return L;
}

function rpAddText(comp, name, txt, fontName, sizePx, rgb, x, y, inT, outT, is3D) {
  var L = comp.layers.addText(txt);
  L.name = name;
  L.inPoint = inT;
  L.outPoint = outT;
  L.motionBlur = true;
  if (is3D) L.threeDLayer = true;
  var p = L.property("Source Text");
  var d = p.value;
  d.font = fontName;
  d.fontSize = sizePx;
  d.fillColor = rgb;
  d.justification = ParagraphJustification.CENTER_JUSTIFY;
  p.setValue(d);
  var sr = L.sourceRectAtTime(inT + 0.05, false);
  var ax = sr.left + sr.width * 0.5;
  var ay = sr.top + sr.height * 0.5;
  L.property("Anchor Point").setValue(is3D ? [ax, ay, 0] : [ax, ay]);
  L.property("Position").setValue(is3D ? [x, y, 0] : [x, y]);
  return L;
}

function rpAppleGlide(layer, tStart, dur, dy, fadeDur, s0, s1) {
  if (!layer) return;
  var d = (typeof dur === "number") ? dur : 0.55;
  var dY = (typeof dy === "number") ? dy : 24;
  var dFade = (typeof fadeDur === "number") ? fadeDur : 0.28;
  var sc0 = (typeof s0 === "number") ? s0 : 96;
  var sc1 = (typeof s1 === "number") ? s1 : 100;

  var pos = layer.property("Position");
  var sc = layer.property("Scale");
  var op = layer.property("Opacity");
  var pEnd = pos.value;
  var sBase = sc.value;

  if (dY !== 0) {
    var kp1 = pos.addKey(tStart); pos.setValueAtKey(kp1, [pEnd[0], pEnd[1] + dY]);
    var kp2 = pos.addKey(tStart + d); pos.setValueAtKey(kp2, [pEnd[0], pEnd[1]]);
    rpEaseKey(pos, kp1, 22, 22);
    rpEaseKey(pos, kp2, 22, 90);
  }
  var ko1 = op.addKey(tStart); op.setValueAtKey(ko1, 0);
  var ko2 = op.addKey(tStart + dFade); op.setValueAtKey(ko2, 100);
  rpEaseKey(op, ko2, 20, 84);

  if (sc0 !== sc1) {
    var ks1 = sc.addKey(tStart); sc.setValueAtKey(ks1, [sBase[0] * sc0 / 100, sBase[1] * sc0 / 100]);
    var ks2 = sc.addKey(tStart + d); sc.setValueAtKey(ks2, [sBase[0] * sc1 / 100, sBase[1] * sc1 / 100]);
    rpEaseKey(sc, ks1, 22, 22);
    rpEaseKey(sc, ks2, 22, 90);
  }
}

function rpAppleBreath(layer, t0, t1, s0, s1) {
  if (!layer) return;
  var sc = layer.property("Scale");
  var k1 = sc.addKey(t0); sc.setValueAtKey(k1, [s0, s0]);
  var k2 = sc.addKey(t1); sc.setValueAtKey(k2, [s1, s1]);
  rpEaseKey(sc, k1, 45, 45);
  rpEaseKey(sc, k2, 45, 55);
}

function rpApplyOvershoot(layer, propName) {
  try {
    var p = layer.property(propName);
    if (p && p.canSetExpression) p.expression = RP_OVERSHOOT_EXPR;
  } catch (e) {}
}

function rpWordPop(layer, tHit, baseX, baseY) {
  var pos = layer.property("Position");
  var sc = layer.property("Scale");
  var op = layer.property("Opacity");
  var kp1 = pos.addKey(tHit); pos.setValueAtKey(kp1, [baseX, baseY + 42]);
  var kp2 = pos.addKey(tHit + 0.22); pos.setValueAtKey(kp2, [baseX, baseY]);
  rpEaseKey(pos, kp1, 24, 90); rpEaseKey(pos, kp2, 90, 24);

  var ks1 = sc.addKey(tHit); sc.setValueAtKey(ks1, [86, 86]);
  var ks2 = sc.addKey(tHit + 0.16); sc.setValueAtKey(ks2, [104, 104]);
  var ks3 = sc.addKey(tHit + 0.30); sc.setValueAtKey(ks3, [100, 100]);
  rpEaseKey(sc, ks1, 20, 88); rpEaseKey(sc, ks2, 88, 70);

  var ko1 = op.addKey(tHit); op.setValueAtKey(ko1, 0);
  var ko2 = op.addKey(tHit + 0.10); op.setValueAtKey(ko2, 100);
}

function rpHookNoirPreFlash(layer, t0, tUnlock, saturationPct) {
  var hs = layer.Effects.addProperty("ec.color.huesaturation");
  var sat = hs.property("Master Saturation");
  var k1 = sat.addKey(t0); sat.setValueAtKey(k1, saturationPct || -95);
  var k2 = sat.addKey(tUnlock - 0.04); sat.setValueAtKey(k2, saturationPct || -95);
  var k3 = sat.addKey(tUnlock + 0.12); sat.setValueAtKey(k3, 0);
  rpEaseKey(sat, k2, 20, 90);
}

function rpExposureFlash(layer, hitT, peakEV, durFrames) {
  var fx = layer.Effects.addProperty("ec.color.exposure");
  var ev = fx.property("Master").property("Exposure");
  var d = (durFrames || 6) / 30.0;
  var k1 = ev.addKey(hitT); ev.setValueAtKey(k1, peakEV || 1.6);
  var k2 = ev.addKey(hitT + d); ev.setValueAtKey(k2, 0.0);
  rpEaseKey(ev, k1, 30, 88);
  rpEaseKey(ev, k2, 88, 30);
}

function rpBeatGlitchHit(layer, hitT, frames) {
  var d = (frames || 3) / 30.0;
  var gl = layer.Effects.addProperty("ec.vr.digitalglitch");
  var amp = gl.property("Master Amplitude");
  var cd = gl.property("Color Distortion");
  amp.setValueAtTime(Math.max(layer.inPoint, hitT - 0.02), 0);
  amp.setValueAtTime(hitT, 38);
  amp.setValueAtTime(hitT + d, 0);
  cd.setValueAtTime(hitT, 28);
  cd.setValueAtTime(hitT + d, 0);

  var ch = layer.Effects.addProperty("ec.vr.chromaticaberrations");
  var ar = ch.property("Aberration (Red)");
  var ab = ch.property("Aberration (Blue)");
  ar.setValueAtTime(Math.max(layer.inPoint, hitT - 0.02), 0);
  ar.setValueAtTime(hitT, 18);
  ar.setValueAtTime(hitT + d, 0);
  ab.setValueAtTime(Math.max(layer.inPoint, hitT - 0.02), 0);
  ab.setValueAtTime(hitT, -18);
  ab.setValueAtTime(hitT + d, 0);
}

// Verified Vector Circle Iris Reveal using Shape Matte (Clean center-out expansion!)
function rpIrisMatchCut(comp, layer, hitT, dur, centerXY) {
  var circ = comp.layers.addShape();
  circ.name = layer.name + "_IrisMatte";
  circ.startTime = layer.inPoint;
  circ.inPoint = layer.inPoint;
  circ.outPoint = layer.outPoint;
  circ.property("Position").setValue(centerXY || [540, 960]);
  var g = circ.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
  var el = g.addProperty("ADBE Vector Shape - Ellipse");
  var sz = el.property("ADBE Vector Ellipse Size");
  var d = dur || 0.34;
  var k1 = sz.addKey(hitT); sz.setValueAtKey(k1, [60, 60]);
  var k2 = sz.addKey(hitT + d); sz.setValueAtKey(k2, [2500, 2500]);
  rpEaseKey(sz, k1, 20, 90);
  g.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue([1, 1, 1, 1]);
  circ.enabled = false;
  circ.moveBefore(layer);
  layer.setTrackMatte(circ, TrackMatteType.ALPHA);
  return circ;
}

function rpWhipPanIn(layer, tIn, dx, dirAngle) {
  var pos = layer.property("Position");
  var baseP = pos.value;
  var k1 = pos.addKey(tIn); pos.setValueAtKey(k1, [baseP[0] + (dx || 820), baseP[1]]);
  var k2 = pos.addKey(tIn + 0.22); pos.setValueAtKey(k2, [baseP[0], baseP[1]]);
  rpEaseKey(pos, k1, 20, 92);

  var db = layer.Effects.addProperty("ec.blur.directional");
  db.property("Direction").setValue(dirAngle || 90);
  var bl = db.property("Blur Length");
  bl.setValueAtTime(tIn, 95);
  bl.setValueAtTime(tIn + 0.20, 0);
}

function rpRackFocusIn(layer, tIn, dur, startBlur) {
  var gb = layer.Effects.addProperty("ec.blur.gaussian");
  var bl = gb.property("Blurriness");
  var d = dur || 0.34;
  var k1 = bl.addKey(tIn); bl.setValueAtKey(k1, startBlur || 28);
  var k2 = bl.addKey(tIn + d); bl.setValueAtKey(k2, 0);
  rpEaseKey(bl, k1, 20, 90);
  rpAppleBreath(layer, tIn, tIn + d + 0.6, 118, 102);
}

function rpSpeedRampClip(layer, tIn, tOutOrDur, fastRate, slowRate) {
  var tOut = (typeof tOutOrDur === "number" && tOutOrDur > tIn + 0.35) ? tOutOrDur : (layer ? layer.outPoint : tIn + 1.5);
  var dur = Math.max(0.5, tOut - tIn);
  var rFast = (typeof fastRate === "number") ? fastRate : 3.2;
  var rSlow = (typeof slowRate === "number") ? slowRate : 0.35;
  var srcDur = (layer && layer.source && layer.source.duration) ? layer.source.duration : 4.0;

  layer.timeRemapEnabled = true;
  var tr = layer.property("ADBE Time Remapping");
  var tP1 = tIn + Math.min(0.38, dur * 0.28);
  var tP2 = tOut - Math.min(0.32, dur * 0.24);
  if (tP2 <= tP1 + 0.15) {
    tP1 = tIn + dur * 0.35;
    tP2 = tIn + dur * 0.72;
  }
  var s1 = Math.min(srcDur * 0.55, (tP1 - tIn) * rFast);
  var s2 = Math.min(srcDur * 0.85, s1 + (tP2 - tP1) * rSlow);
  var s3 = Math.min(Math.max(0.05, srcDur - 0.04), s2 + (tOut - tP2) * (rFast * 0.8));

  var k0 = tr.addKey(tIn); tr.setValueAtKey(k0, 0.0);
  var k1 = tr.addKey(tP1); tr.setValueAtKey(k1, s1);
  var k2 = tr.addKey(tP2); tr.setValueAtKey(k2, s2);
  var k3 = tr.addKey(tOut); tr.setValueAtKey(k3, s3);
  rpEaseKey(tr, k0, 15, 85);
  rpEaseKey(tr, k1, 88, 88);
  rpEaseKey(tr, k2, 88, 25);

  // Visual kinetic punch coupled to ramp-in peak + lightweight directional speed-blur (no heavy ForceMotionBlur stall)
  var sc = layer.property("Scale");
  var baseS = sc.value;
  var ks0 = sc.addKey(tIn); sc.setValueAtKey(ks0, [baseS[0] * 1.18, baseS[1] * 1.18]);
  var ks1 = sc.addKey(tP1 + 0.08); sc.setValueAtKey(ks1, baseS);
  rpEaseKey(sc, ks0, 20, 90);
  try {
    var db = layer.Effects.addProperty("ec.blur.directional");
    db.property("Direction").setValue(0);
    var bl = db.property("Blur Length");
    bl.setValueAtTime(tIn, 22);
    bl.setValueAtTime(tP1, 0);
  } catch (e) {}
}

function rpHalationBloomFlash(layer, hitT, durSec) {
  if (!layer) return;
  var d = (typeof durSec === "number") ? durSec : 0.22;
  var gl = layer.Effects.addProperty("ec.stylize.glow");
  var thr = gl.property("Glow Threshold");
  var rad = gl.property("Glow Radius");
  var itn = gl.property("Glow Intensity");
  thr.setValueAtTime(Math.max(layer.inPoint, hitT - 0.05), 95);
  thr.setValueAtTime(hitT, 62);
  thr.setValueAtTime(hitT + d, 95);
  rad.setValueAtTime(hitT, 48);
  itn.setValueAtTime(Math.max(layer.inPoint, hitT - 0.05), 0);
  itn.setValueAtTime(hitT, 1.05);
  itn.setValueAtTime(hitT + d, 0);
  rpExposureFlash(layer, hitT, 0.72, Math.max(2, Math.min(3, Math.round(d * 14))));
}

function rpAddRectMask(layer, x0, y0, x1, y1) {
  var masks = layer.property("ADBE Mask Parade");
  var m = masks.addProperty("ADBE Mask Atom");
  var mp = m.property("ADBE Mask Shape");
  var sh = new Shape();
  sh.vertices = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  sh.closed = true;
  mp.setValue(sh);
  return m;
}

function rpMakeRoundedShape(comp, name, cx, cy, w, h, roundness, fillRgb, fillAlphaPct, strokeRgb, strokeAlphaPct, strokeW, tIn, tOut) {
  var sh = comp.layers.addShape();
  sh.name = name;
  sh.startTime = tIn; sh.inPoint = tIn; sh.outPoint = tOut;
  sh.motionBlur = true;
  sh.property("Transform").property("Position").setValue([cx, cy]);
  var g = sh.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
  var rect = g.addProperty("ADBE Vector Shape - Rect");
  rect.property("ADBE Vector Rect Size").setValue([w, h]);
  rect.property("ADBE Vector Rect Roundness").setValue(roundness || 32);
  if (strokeW > 0) {
    var st = g.addProperty("ADBE Vector Graphic - Stroke");
    st.property("ADBE Vector Stroke Color").setValue(strokeRgb || [1, 1, 1, 1]);
    st.property("ADBE Vector Stroke Opacity").setValue(strokeAlphaPct || 28);
    st.property("ADBE Vector Stroke Width").setValue(strokeW);
  }
  var alphaVal = (typeof fillAlphaPct === "number") ? fillAlphaPct : 58;
  if (alphaVal > 0) {
    var fl = g.addProperty("ADBE Vector Graphic - Fill");
    fl.property("ADBE Vector Fill Color").setValue(fillRgb || [0.169, 0.180, 0.200, 1]);
    fl.property("ADBE Vector Fill Opacity").setValue(alphaVal);
  }
  return sh;
}

// 2026 Liquid Glass Badge (True Rounded Shape Matte + Blur Adjustment + Specular Stroke + Light Sweep + Arabic Text)
function rpLiquidGlassCard(comp, name, titleTxt, subTxt, cx, cy, w, h, tIn, tOut, fontName) {
  var adj = comp.layers.addSolid([1, 1, 1], name + "_BlurBG", comp.width, comp.height, 1, tOut - tIn);
  adj.adjustmentLayer = true;
  adj.startTime = tIn; adj.inPoint = tIn; adj.outPoint = tOut;
  var gb = adj.Effects.addProperty("ec.blur.gaussian");
  gb.property("Blurriness").setValue(30);
  gb.property("Repeat Edge Pixels").setValue(true);

  var blurMatte = rpMakeRoundedShape(comp, name + "_BlurMatte", cx, cy, w, h, 34, [1, 1, 1, 1], 100, [1, 1, 1, 1], 0, 0, tIn, tOut);
  blurMatte.enabled = false;
  adj.setTrackMatte(blurMatte, TrackMatteType.ALPHA);

  var glassBody = rpMakeRoundedShape(
    comp, name + "_Glass", cx, cy, w, h, 34,
    [0.169, 0.180, 0.200, 1], 66,
    [1.0, 1.0, 1.0, 1], 32, 2.5,
    tIn, tOut
  );
  rpAppleGlide(glassBody, tIn, 0.38, 28, 0.22, 96, 100);

  var sw = glassBody.Effects.addProperty("ec.generate.cclightsweep");
  sw.property("Sweep Intensity").setValue(28);
  sw.property("Width").setValue(110);
  sw.property("Center").setValueAtTime(tIn + 0.08, [cx - w * 0.45, cy]);
  sw.property("Center").setValueAtTime(tIn + 0.65, [cx + w * 0.45, cy]);

  var t1 = rpAddText(comp, name + "_Title", titleTxt, fontName || "Alexandria", 42, AUTO_PALETTE.WHITE, cx, cy - 18, tIn + 0.06, tOut, false);
  rpAppleGlide(t1, tIn + 0.06, 0.34, 18, 0.20, 96, 100);

  if (subTxt) {
    var t2 = rpAddText(comp, name + "_Sub", subTxt, "IBMPlexSansArabic-SemiBold", 28, AUTO_PALETTE.AMBER, cx, cy + 32, tIn + 0.12, tOut, false);
    rpAppleGlide(t2, tIn + 0.12, 0.34, 14, 0.20, 96, 100);
  }
}

// Bento 3-Column Shutter Slot (Natively safe for 360x640 Sub-480p raw clips!)
function rpBentoColumnSlot(comp, impFn, name, mediaPath, colIdx, tIn, tOut, offsetSec, slideDown) {
  var L = rpAddClip(comp, impFn, name, mediaPath, tIn, tOut, offsetSec, false);
  var colW = comp.width / 3.0; // 360px
  var xCenter = colW * colIdx + colW * 0.5;
  L.property("Position").setValue([xCenter, comp.height / 2]);
  var itemW = L.source.width || 360, itemH = L.source.height || 640;
  var s = Math.max(colW / itemW, comp.height / itemH) * 100.0;
  L.property("Scale").setValue([s, s]);

  var lw = L.Effects.addProperty("ec.transition.linearwipe");
  lw.property("Wipe Angle").setValue(slideDown ? 180 : 0);
  lw.property("Feather").setValue(0);
  var lc = lw.property("Transition Completion");
  var k1 = lc.addKey(tIn); lc.setValueAtKey(k1, 100);
  var k2 = lc.addKey(tIn + 0.30); lc.setValueAtKey(k2, 0);
  rpEaseKey(lc, k1, 20, 90);

  var x0 = (itemW - colW / (s / 100.0)) * 0.5;
  var x1 = itemW - x0;
  rpAddRectMask(L, x0, 0, x1, itemH);
  return L;
}

// 3-Row Horizontal Stack Slot (1080x636 full-width strips stacked vertically; never crops devices horizontally!)
function rpHorizontalRowSlot(comp, impFn, name, mediaPath, rowIdx, tIn, tOut, offsetSec, wipeRight, yShiftPx) {
  var rowH = 636;
  var centers = [318, 960, 1602];
  var cy = centers[rowIdx % 3];

  var L = rpAddClip(comp, impFn, name, mediaPath, tIn, tOut, offsetSec || 0, false);
  var itemW = L.source.width || 1080, itemH = L.source.height || 1920;
  var s = Math.max(comp.width / itemW, rowH / itemH) * 100.0;
  L.property("Scale").setValue([s, s]);
  L.property("Position").setValue([comp.width / 2, cy + (yShiftPx || 0)]);

  var lw = L.Effects.addProperty("ec.transition.linearwipe");
  lw.property("Wipe Angle").setValue(wipeRight ? 90 : 270);
  lw.property("Feather").setValue(0);
  var lc = lw.property("Transition Completion");
  var k1 = lc.addKey(tIn); lc.setValueAtKey(k1, 100);
  var k2 = lc.addKey(tIn + 0.26); lc.setValueAtKey(k2, 0);
  rpEaseKey(lc, k1, 20, 90);

  var matte = rpMakeRoundedShape(
    comp, name + "_RowMatte", comp.width / 2, cy, comp.width, rowH, 0,
    [1, 1, 1, 1], 100, [1, 1, 1, 1], 0, 0, tIn, tOut
  );
  matte.enabled = false;
  matte.moveBefore(L);
  L.setTrackMatte(matte, TrackMatteType.ALPHA);
  return L;
}

// Photo Beat-Burst Stack (Darkened studio backdrop wash + BRIGHT elevated cards!)
function rpPhotoBeatBurst(comp, impFn, photoPaths, beatTimes, tEnd) {
  var darkWash = comp.layers.addSolid(AUTO_PALETTE.DARK, "PhotoBurst_DarkBackdrop", comp.width, comp.height, 1, tEnd - beatTimes[0]);
  darkWash.startTime = beatTimes[0]; darkWash.inPoint = beatTimes[0]; darkWash.outPoint = tEnd;
  darkWash.property("Opacity").setValueAtTime(beatTimes[0], 0);
  darkWash.property("Opacity").setValueAtTime(beatTimes[0] + 0.10, 78);

  var layers = [];
  var tilts = [-4.0, 3.2, -2.4, 3.6, -3.0, 2.0];
  for (var i = 0; i < photoPaths.length; i++) {
    var tIn = beatTimes[i];
    var tilt = tilts[i % tilts.length];
    var L = comp.layers.add(impFn(photoPaths[i]));
    L.name = "PhotoBurst_" + (i + 1);
    L.startTime = tIn; L.inPoint = tIn; L.outPoint = tEnd;
    L.motionBlur = true;
    var itemW = L.source.width || 960;
    var targetScale = (780.0 / itemW) * 100.0;
    L.property("Position").setValue([540, 860]);
    L.property("Rotation").setValue(tilt);

    // Brighten foreground cards so they pop crisply over the darkened backdrop
    try {
      var exp = L.Effects.addProperty("ec.color.exposure");
      exp.property("Master").property("Exposure").setValue(0.42);
      var lum = L.Effects.addProperty("ec.color.lumetri");
      lum.property("Contrast").setValue(12);
      lum.property("Saturation").setValue(108);
    } catch (e) {}

    var sc = L.property("Scale");
    var k1 = sc.addKey(tIn); sc.setValueAtKey(k1, [targetScale * 1.16, targetScale * 1.16]);
    var k2 = sc.addKey(tIn + 0.16); sc.setValueAtKey(k2, [targetScale * 0.98, targetScale * 0.98]);
    var k3 = sc.addKey(tIn + 0.28); sc.setValueAtKey(k3, [targetScale, targetScale]);
    rpEaseKey(sc, k1, 20, 88); rpEaseKey(sc, k2, 88, 60);

    var op = L.property("Opacity");
    op.setValueAtTime(tIn, 0);
    op.setValueAtTime(tIn + 0.06, 100);

    var frameMatte = rpMakeRoundedShape(
      comp, "PhotoMatte_" + (i + 1), 540, 860, 780, 1040, 36,
      [1, 1, 1, 1], 100, [1, 1, 1, 1], 0, 0, tIn, tEnd
    );
    frameMatte.property("Transform").property("Rotation").setValue(tilt);
    frameMatte.enabled = false;
    L.setTrackMatte(frameMatte, TrackMatteType.ALPHA);

    var border = rpMakeRoundedShape(
      comp, "PhotoBorder_" + (i + 1), 540, 860, 780, 1040, 36,
      [0, 0, 0, 0], 0, [1, 1, 1, 1], 68, 3.5, tIn, tEnd
    );
    border.property("Transform").property("Rotation").setValue(tilt);
    border.property("Transform").property("Opacity").setValueAtTime(tIn, 0);
    border.property("Transform").property("Opacity").setValueAtTime(tIn + 0.08, 100);
    layers.push(L);
  }
  return layers;
}

// 3-Layer Moving-Subject Depth Matte (Background -> Hero Word -> Luma Matte Cutout)
function rpRvmDepthSandwich(comp, impFn, bgPath, mattePath, wordTxt, fontName, sizePx, yPos, tIn, tOut, offsetSec) {
  var bg = rpAddClip(comp, impFn, "RVM_BG", bgPath, tIn, tOut, offsetSec || 0, false);
  var txt = rpAddText(comp, "RVM_Behind_Word", wordTxt, fontName || "Lalezar", sizePx || 275, AUTO_PALETTE.AMBER, 540, yPos || 780, tIn, tOut, false);
  var gl = txt.Effects.addProperty("ec.stylize.glow");
  gl.property("Glow Threshold").setValue(55);
  gl.property("Glow Radius").setValue(36);
  gl.property("Glow Intensity").setValue(1.1);
  rpWordPop(txt, tIn + 0.04, 540, yPos || 780);

  var fg = rpAddClip(comp, impFn, "RVM_FG", bgPath, tIn, tOut, offsetSec || 0, false);
  var mat = rpAddClip(comp, impFn, "RVM_Matte", mattePath, tIn, tOut, offsetSec || 0, false);
  mat.enabled = false;
  fg.setTrackMatte(mat, TrackMatteType.LUMA);
  return { bg: bg, text: txt, fg: fg, matte: mat };
}

function rpAddGlobalGrade(comp, dur) {
  var grade = comp.layers.addSolid([1, 1, 1], "RP_2026_Grade_Grain", comp.width, comp.height, 1, dur);
  grade.adjustmentLayer = true;
  grade.startTime = 0; grade.inPoint = 0; grade.outPoint = dur;

  var lum = grade.Effects.addProperty("ec.color.lumetri");
  try {
    lum.property("Contrast").setValue(10);
    lum.property("Highlights").setValue(-16);
    lum.property("Shadows").setValue(-6);
    lum.property("Saturation").setValue(94);
  } catch (e) {}

  var ns = grade.Effects.addProperty("ec.noise.noise");
  try {
    ns.property("Amount of Noise").setValue(2.5);
    ns.property("Use Color Noise").setValue(false);
  } catch (e) {}
  return grade;
}

function rpBuildFinaleBrandLock(comp, impFn, bgClipPath, logoPath, tStart, tEnd, brandTitle, handleTxt, locTxt) {
  if (bgClipPath) {
    var fbg = rpAddClip(comp, impFn, "Finale_BG_Clip", bgClipPath, tStart, tEnd, 0, false);
    rpAppleBreath(fbg, tStart, tEnd, 108, 100);
  }
  var wash = comp.layers.addSolid(RP_PALETTE.DARK, "Finale_Dark_Wash", comp.width, comp.height, 1, tEnd - tStart);
  wash.startTime = tStart; wash.inPoint = tStart; wash.outPoint = tEnd;
  wash.property("Opacity").setValueAtTime(tStart, 0);
  wash.property("Opacity").setValueAtTime(tStart + 0.25, 86);
  var vig = wash.Effects.addProperty("ec.stylize.ccvignette");
  vig.property("Amount").setValue(95);

  var logo = comp.layers.add(impFn(logoPath));
  logo.name = "Finale_RP_Logo";
  logo.startTime = tStart; logo.inPoint = tStart; logo.outPoint = tEnd;
  logo.motionBlur = true;
  logo.property("Position").setValue([540, 720]);
  var lsc = logo.property("Scale");
  var k1 = lsc.addKey(tStart); lsc.setValueAtKey(k1, [42, 42]);
  var k2 = lsc.addKey(tStart + 0.24); lsc.setValueAtKey(k2, [28, 28]);
  rpEaseKey(lsc, k1, 20, 90);
  var lg = logo.Effects.addProperty("ec.stylize.glow");
  lg.property("Glow Radius").setValue(38);
  lg.property("Glow Intensity").setValueAtTime(tStart, 1.8);
  lg.property("Glow Intensity").setValueAtTime(tStart + 0.34, 0.35);

  var rule = comp.layers.addSolid(RP_PALETTE.CRIMSON, "Finale_Crimson_Rule", 400, 4, 1, tEnd - tStart);
  rule.startTime = tStart + 0.04; rule.inPoint = tStart + 0.04; rule.outPoint = tEnd;
  rule.property("Position").setValue([540, 882]);
  var rsc = rule.property("Scale");
  var rk1 = rsc.addKey(tStart + 0.04); rsc.setValueAtKey(rk1, [0, 100]);
  var rk2 = rsc.addKey(tStart + 0.24); rsc.setValueAtKey(rk2, [100, 100]);
  rpEaseKey(rsc, rk1, 20, 88);

  var bTxt = rpAddText(comp, "Finale_Brand", brandTitle || "المهندس إكسبريس", "Alexandria", 46, AUTO_PALETTE.WHITE, 540, 945, tStart + 0.06, tEnd, false);
  rpAppleGlide(bTxt, tStart + 0.06, 0.24, 14, 0.14, 96, 100);

  var hTxt = rpAddText(comp, "Finale_Handle", handleTxt || "@almohandes.express", "IBMPlexSansArabic-Bold", 36, AUTO_PALETTE.AMBER, 540, 1010, tStart + 0.08, tEnd, false);
  rpAppleGlide(hTxt, tStart + 0.08, 0.24, 12, 0.14, 96, 100);

  var locL = rpAddText(comp, "Finale_Loc", locTxt || "قطع غيار أصلية · زيوت · عفشة", "IBMPlexSansArabic-SemiBold", 30, AUTO_PALETTE.TITANIUM, 540, 1074, tStart + 0.10, tEnd, false);
  rpAppleGlide(locL, tStart + 0.10, 0.24, 10, 0.14, 96, 100);
}

// Engine Registry Standard Helpers (Hard Cut, Zoom Through, Impact Shake)
function rpHardCutClean(layer, tIn, tOut) {
  if (!layer) return;
  rpAppleBreath(layer, tIn, tOut, 100, 104);
}

function rpZoomThrough(layer, tIn, dur, startScale) {
  if (!layer) return;
  var d = (typeof dur === "number") ? dur : 0.24;
  var s0 = (typeof startScale === "number") ? startScale : 128;
  var sc = layer.property("Scale");
  var sBase = sc.value;
  var k1 = sc.addKey(tIn); sc.setValueAtKey(k1, [sBase[0] * s0 / 100, sBase[1] * s0 / 100]);
  var k2 = sc.addKey(tIn + d); sc.setValueAtKey(k2, [sBase[0], sBase[1]]);
  rpEaseKey(sc, k1, 20, 92);
  rpEaseKey(sc, k2, 92, 20);
}

function rpImpactShake(layer, hitT, ampPx, frames) {
  if (!layer) return;
  var pos = layer.property("Position");
  var p0 = pos.value;
  var a = (typeof ampPx === "number") ? ampPx : 18;
  var n = (typeof frames === "number") ? frames : 6;
  for (var i = 0; i <= n; i++) {
    var t = hitT + i / 30.0;
    var decay = (n - i) / n;
    var dx = (i % 2 === 0 ? 1 : -1) * a * decay * 0.6;
    var dy = (i % 3 === 0 ? -1 : 1) * a * decay;
    pos.setValueAtTime(t, i === n ? [p0[0], p0[1]] : [p0[0] + dx, p0[1] + dy]);
  }
}

function rpHexToRgb01(hex) {
  var s = String(hex || "#FFFFFF").replace("#", "");
  if (s.length !== 6) return [1, 1, 1];
  return [
    parseInt(s.substring(0, 2), 16) / 255.0,
    parseInt(s.substring(2, 4), 16) / 255.0,
    parseInt(s.substring(4, 6), 16) / 255.0
  ];
}

// Magnifier Loupe: Ellipse TrackMatte.ALPHA zooming sourceLayer detail + crisp 2px rim
function rpMagnifierLoupe(comp, sourceLayer, tIn, tOut, cx, cy, radiusPx, zoomPct, accentHex) {
  if (!comp || !sourceLayer) return null;
  var r = (typeof radiusPx === "number") ? radiusPx : 170;
  var z = (typeof zoomPct === "number") ? zoomPct : 180;
  var x = (typeof cx === "number") ? cx : comp.width * 0.5;
  var y = (typeof cy === "number") ? cy : comp.height * 0.48;
  var dur = Math.max(0.4, tOut - tIn);
  var popD = Math.min(0.24, dur * 0.25);

  var zoomLayer = sourceLayer.duplicate();
  zoomLayer.name = "Loupe_Zoom";
  zoomLayer.startTime = sourceLayer.startTime;
  zoomLayer.inPoint = tIn;
  zoomLayer.outPoint = tOut;
  zoomLayer.property("Anchor Point").setValue([x, y]);
  zoomLayer.property("Position").setValue([x, y]);
  var baseS = sourceLayer.property("Scale").value;
  zoomLayer.property("Scale").setValue([baseS[0] * z / 100.0, baseS[1] * z / 100.0]);

  var matte = comp.layers.addShape();
  matte.name = "Loupe_Matte";
  matte.inPoint = tIn;
  matte.outPoint = tOut;
  var grp = matte.property("Contents").addProperty("ADBE Vector Group");
  var ell = grp.property("Contents").addProperty("ADBE Vector Shape - Ellipse");
  ell.property("Size").setValue([r * 2, r * 2]);
  var fill = grp.property("Contents").addProperty("ADBE Vector Graphic - Fill");
  fill.property("Color").setValue([1, 1, 1]);
  matte.property("Transform").property("Position").setValue([x, y]);
  var ms = matte.property("Transform").property("Scale");
  var mk1 = ms.addKey(tIn); ms.setValueAtKey(mk1, [0, 0]);
  var mk2 = ms.addKey(tIn + popD); ms.setValueAtKey(mk2, [104, 104]);
  var mk3 = ms.addKey(tIn + popD + 0.12); ms.setValueAtKey(mk3, [100, 100]);
  var mk4 = ms.addKey(tOut - 0.16); ms.setValueAtKey(mk4, [100, 100]);
  var mk5 = ms.addKey(tOut); ms.setValueAtKey(mk5, [0, 0]);
  rpEaseKey(ms, mk1, 20, 90);
  rpEaseKey(ms, mk2, 90, 20);
  matte.enabled = false;

  zoomLayer.moveAfter(matte);
  zoomLayer.trackMatteType = TrackMatteType.ALPHA;

  var ring = comp.layers.addShape();
  ring.name = "Loupe_Rim";
  ring.inPoint = tIn;
  ring.outPoint = tOut;
  var rGrp = ring.property("Contents").addProperty("ADBE Vector Group");
  var rEll = rGrp.property("Contents").addProperty("ADBE Vector Shape - Ellipse");
  rEll.property("Size").setValue([r * 2, r * 2]);
  var rStroke = rGrp.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
  rStroke.property("Color").setValue(rpHexToRgb01(accentHex || "#FFFFFF"));
  rStroke.property("Stroke Width").setValue(3);
  rStroke.property("Opacity").setValue(88);
  ring.property("Transform").property("Position").setValue([x, y]);
  var rs = ring.property("Transform").property("Scale");
  var rk1 = rs.addKey(tIn); rs.setValueAtKey(rk1, [0, 0]);
  var rk2 = rs.addKey(tIn + popD); rs.setValueAtKey(rk2, [104, 104]);
  var rk3 = rs.addKey(tIn + popD + 0.12); rs.setValueAtKey(rk3, [100, 100]);
  var rk4 = rs.addKey(tOut - 0.16); rs.setValueAtKey(rk4, [100, 100]);
  var rk5 = rs.addKey(tOut); rs.setValueAtKey(rk5, [0, 0]);
  rpEaseKey(rs, rk1, 20, 90);
  rpEaseKey(rs, rk2, 90, 20);
  ring.moveBefore(matte);
  return { zoom: zoomLayer, matte: matte, ring: ring };
}

// Tracked Callout: 1-2px hairline leader + anchor dot + Zero-Box PNG label locked to trackPoints [[t, x, y], ...]
function rpTrackedCallout(comp, trackPoints, labelLayer, tIn, tOut, accentHex, offsetDx, offsetDy) {
  if (!comp || !trackPoints || trackPoints.length === 0) return null;
  var dx = (typeof offsetDx === "number") ? offsetDx : 160;
  var dy = (typeof offsetDy === "number") ? offsetDy : -140;
  var rgb = rpHexToRgb01(accentHex || "#FFFFFF");

  var dot = comp.layers.addShape();
  dot.name = "Callout_AnchorDot";
  dot.inPoint = tIn;
  dot.outPoint = tOut;
  var dGrp = dot.property("Contents").addProperty("ADBE Vector Group");
  var dEll = dGrp.property("Contents").addProperty("ADBE Vector Shape - Ellipse");
  dEll.property("Size").setValue([14, 14]);
  var dFill = dGrp.property("Contents").addProperty("ADBE Vector Graphic - Fill");
  dFill.property("Color").setValue(rgb);
  var dPos = dot.property("Transform").property("Position");
  for (var i = 0; i < trackPoints.length; i++) {
    var pt = trackPoints[i];
    dPos.setValueAtTime(tIn + pt[0], [pt[1], pt[2]]);
  }
  var dOp = dot.property("Transform").property("Opacity");
  dOp.setValueAtTime(tIn, 0);
  dOp.setValueAtTime(tIn + 0.15, 100);
  dOp.setValueAtTime(tOut - 0.15, 100);
  dOp.setValueAtTime(tOut, 0);

  var stem = comp.layers.addShape();
  stem.name = "Callout_Hairline";
  stem.inPoint = tIn;
  stem.outPoint = tOut;
  var sGrp = stem.property("Contents").addProperty("ADBE Vector Group");
  var sPath = sGrp.property("Contents").addProperty("ADBE Vector Shape - Group");
  var myShape = new Shape();
  myShape.vertices = [[0, 0], [dx * 0.45, dy], [dx, dy]];
  myShape.closed = false;
  sPath.property("Path").setValue(myShape);
  var sStroke = sGrp.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
  sStroke.property("Color").setValue([1, 1, 1]);
  sStroke.property("Stroke Width").setValue(2);
  sStroke.property("Opacity").setValue(78);
  var sPos = stem.property("Transform").property("Position");
  for (var j = 0; j < trackPoints.length; j++) {
    var pt2 = trackPoints[j];
    sPos.setValueAtTime(tIn + pt2[0], [pt2[1], pt2[2]]);
  }
  var sOp = stem.property("Transform").property("Opacity");
  sOp.setValueAtTime(tIn, 0);
  sOp.setValueAtTime(tIn + 0.18, 100);
  sOp.setValueAtTime(tOut - 0.15, 100);
  sOp.setValueAtTime(tOut, 0);

  if (labelLayer) {
    labelLayer.inPoint = tIn;
    labelLayer.outPoint = tOut;
    var lPos = labelLayer.property("Transform").property("Position");
    for (var k = 0; k < trackPoints.length; k++) {
      var pt3 = trackPoints[k];
      lPos.setValueAtTime(tIn + pt3[0], [Math.min(comp.width - 180, Math.max(180, pt3[1] + dx)), Math.min(comp.height - 260, Math.max(220, pt3[2] + dy - 34))]);
    }
    var lOp = labelLayer.property("Transform").property("Opacity");
    lOp.setValueAtTime(tIn + 0.06, 0);
    lOp.setValueAtTime(tIn + 0.24, 100);
    lOp.setValueAtTime(tOut - 0.16, 100);
    lOp.setValueAtTime(tOut, 0);
  }
  return { dot: dot, stem: stem, label: labelLayer };
}

// ============================================================================
// LEVEL B: EffectCraft Native Pro Transitions & MotionKit Behaviors (v3.0)
// ============================================================================

function _rpEnsureEdgeSafeScale(layer, minScalePct) {
  try {
    var mt = layer.Effects.addProperty("ADBE Tile");
    try { mt.property("Output Width").setValue(220); } catch (e1) {}
    try { mt.property("Output Height").setValue(220); } catch (e2) {}
    try { mt.property("Mirror Edges").setValue(true); } catch (e3) {}
  } catch (e) {}
  try {
    var sc = layer.property("Transform").property("Scale");
    var v = sc.value;
    if (v[0] < minScalePct) sc.setValue([v[0] * (minScalePct / 100.0), v[1] * (minScalePct / 100.0)]);
  } catch (e4) {}
}

// 1. Pull-In Snap Zoom (CapCut/Apple high-velocity push)
function rpPullInZoom(layer, tIn, durSec, peakScalePct) {
  if (!layer) return;
  var d = (typeof durSec === "number") ? durSec : 0.28;
  var pk = (typeof peakScalePct === "number") ? peakScalePct : 132;
  var sc = layer.property("Transform").property("Scale");
  var b = sc.value;
  var k1 = sc.addKey(tIn); sc.setValueAtKey(k1, [b[0], b[1]]);
  var k2 = sc.addKey(tIn + d); sc.setValueAtKey(k2, [b[0] * pk / 100.0, b[1] * pk / 100.0]);
  rpEaseKey(sc, k1, 18, 92);
  rpEaseKey(sc, k2, 92, 18);
  try {
    var rb = layer.Effects.addProperty("ec.blur.ccradialfast");
    var am = rb.property("Amount");
    am.setValueAtTime(tIn, 0);
    am.setValueAtTime(tIn + d * 0.6, 52);
    am.setValueAtTime(tIn + d, 0);
  } catch (e) {}
}

// 2. Pull-Out Snap Entry (High scale + smooth radial settle, edge-safe without negative Lens size)
function rpPullOutSnap(layer, tIn, durSec, startScalePct) {
  if (!layer) return;
  var d = (typeof durSec === "number") ? durSec : 0.28;
  var s0 = (typeof startScalePct === "number") ? startScalePct : 142;
  var sc = layer.property("Transform").property("Scale");
  var b = sc.value;
  var k1 = sc.addKey(tIn); sc.setValueAtKey(k1, [b[0] * s0 / 100.0, b[1] * s0 / 100.0]);
  var k2 = sc.addKey(tIn + d); sc.setValueAtKey(k2, [b[0], b[1]]);
  rpEaseKey(sc, k1, 20, 92);
  rpEaseKey(sc, k2, 92, 20);
  try {
    var rb = layer.Effects.addProperty("ec.blur.ccradialfast");
    var am = rb.property("Amount");
    am.setValueAtTime(tIn, 32);
    am.setValueAtTime(tIn + d, 0);
  } catch (e) {}
}

// 3. Warp Slide (Motivated directional whip slide + Mirror Tile edge-safe + Directional Blur)
function rpWarpSlide(layer, tIn, dirSign, distPx, durSec) {
  if (!layer) return;
  _rpEnsureEdgeSafeScale(layer, 108);
  var dir = (typeof dirSign === "number" && dirSign < 0) ? -1 : 1;
  var dist = (typeof distPx === "number") ? distPx : 680;
  var d = (typeof durSec === "number") ? durSec : 0.24;
  var pos = layer.property("Transform").property("Position");
  var p0 = pos.value;
  var k1 = pos.addKey(tIn); pos.setValueAtKey(k1, [p0[0] + dir * dist, p0[1]]);
  var k2 = pos.addKey(tIn + d); pos.setValueAtKey(k2, [p0[0], p0[1]]);
  rpEaseKey(pos, k1, 18, 94);
  rpEaseKey(pos, k2, 94, 18);
  try {
    var db = layer.Effects.addProperty("ADBE Motion Blur");
    db.property("Direction").setValue(90);
    var bl = db.property("Blur Length");
    bl.setValueAtTime(tIn, 85);
    bl.setValueAtTime(tIn + d, 0);
  } catch (e) {}
}

// 4. Whip Spin 90 via Null Parent + Mirror Edges + Radial Blur (zero black corners!)
function rpWhipSpin90(comp, layer, tIn, dirSign, durSec) {
  if (!comp || !layer) return null;
  _rpEnsureEdgeSafeScale(layer, 128);
  var d = (typeof durSec === "number") ? durSec : 0.26;
  var sgn = (typeof dirSign === "number" && dirSign < 0) ? -1 : 1;
  var rig = comp.layers.addNull();
  rig.name = "SpinRig_" + layer.name;
  rig.inPoint = tIn;
  rig.outPoint = layer.outPoint;
  rig.property("Transform").property("Position").setValue([comp.width * 0.5, comp.height * 0.5]);
  rig.moveBefore(layer);
  layer.parent = rig;

  var rot = rig.property("Transform").property("Rotation");
  var k1 = rot.addKey(tIn); rot.setValueAtKey(k1, -sgn * 45);
  var k2 = rot.addKey(tIn + d); rot.setValueAtKey(k2, 0);
  rpEaseKey(rot, k1, 16, 94);
  rpEaseKey(rot, k2, 94, 18);

  var sc = rig.property("Transform").property("Scale");
  var ks1 = sc.addKey(tIn); sc.setValueAtKey(ks1, [126, 126]);
  var ks2 = sc.addKey(tIn + d); sc.setValueAtKey(ks2, [100, 100]);
  rpEaseKey(sc, ks1, 18, 92);
  try {
    var rb = layer.Effects.addProperty("ec.blur.ccradialfast");
    var am = rb.property("Amount");
    am.setValueAtTime(tIn, 64);
    am.setValueAtTime(tIn + d, 0);
  } catch (e) {}
  return rig;
}

// 5. Optical Light Leak Overlay (Screen blend 60-80% opacity, warm amber/crimson sweep)
function rpOpticalLightLeak(comp, name, tIn, durSec, tintRgb) {
  if (!comp) return null;
  var d = (typeof durSec === "number") ? durSec : 0.34;
  var rgb = tintRgb || [1.0, 0.52, 0.14];
  var leak = comp.layers.addSolid(rgb, name || "Optical_LightLeak", comp.width, comp.height, 1, d);
  leak.startTime = tIn; leak.inPoint = tIn; leak.outPoint = tIn + d;
  try { leak.blendingMode = BlendingMode.SCREEN; } catch (e) {}
  try {
    var gb = leak.Effects.addProperty("ADBE Gaussian Blur 2");
    gb.property("Blurriness").setValue(140);
  } catch (e2) {}
  try {
    var rmp = leak.Effects.addProperty("ADBE Ramp");
    rmp.property("Start of Ramp").setValue([0, comp.height * 0.25]);
    rmp.property("End of Ramp").setValue([comp.width, comp.height * 0.78]);
    rmp.property("Start Color").setValue([rgb[0], rgb[1], rgb[2], 1]);
    rmp.property("End Color").setValue([0.08, 0.02, 0.0, 1]);
  } catch (e3) {}
  var op = leak.property("Transform").property("Opacity");
  op.setValueAtTime(tIn, 0);
  op.setValueAtTime(tIn + d * 0.45, 72);
  op.setValueAtTime(tIn + d, 0);
  return leak;
}

// 6. Halation Bloom Wipe (warm highlight glow pulse across transition boundary)
function rpHalationBloomWipe(layer, hitT, durSec) {
  rpHalationBloomFlash(layer, hitT, (typeof durSec === "number") ? durSec : 0.22);
}

// 7. Micro-Flash 2F (Strictly <= 2 frames / 0.067s crisp downbeat accent, never prolonged whiteout)
function rpMicroFlash2F(layer, hitT) {
  if (!layer) return;
  rpExposureFlash(layer, hitT, 1.25, 2);
}

// 8. Lens Blur Dissolve (Optical camera rack defocus out/in)
function rpLensBlurDissolve(layer, tIn, durSec) {
  if (!layer) return;
  var d = (typeof durSec === "number") ? durSec : 0.30;
  try {
    var lb = layer.Effects.addProperty("ADBE Camera Lens Blur");
    var br = lb.property("Blur Radius");
    br.setValueAtTime(tIn, 32);
    br.setValueAtTime(tIn + d, 0);
  } catch (e) {
    rpRackFocusIn(layer, tIn, d, 28);
  }
}

// 9. Luma Fade (Clean dark exposure + opacity settle)
function rpLumaFade(layer, tIn, durSec) {
  if (!layer) return;
  var d = (typeof durSec === "number") ? durSec : 0.28;
  var op = layer.property("Transform").property("Opacity");
  op.setValueAtTime(tIn, 0);
  op.setValueAtTime(tIn + d, 100);
  try {
    var ex = layer.Effects.addProperty("ADBE Exposure2");
    var ev = ex.property("Exposure");
    ev.setValueAtTime(tIn, -1.2);
    ev.setValueAtTime(tIn + d, 0.0);
  } catch (e) {}
}

// 10. Bento Z-Depth Rig (Multi-plane Z cards + Camera Lens Defocus on outer backdrop, inspired by REF-03_005)
function rpBentoZDepthRig(comp, impFn, bgPath, heroCardPath, accentPaths, tIn, tOut) {
  if (!comp) return [];
  var created = [];
  var bg = rpAddClip(comp, impFn, "BentoZ_BG", bgPath, tIn, tOut, 0, false);
  try {
    var ex = bg.Effects.addProperty("ADBE Exposure2");
    ex.property("Exposure").setValue(-1.5);
    var lb = bg.Effects.addProperty("ADBE Camera Lens Blur");
    lb.property("Blur Radius").setValue(24);
  } catch (e) {}
  created.push(bg);

  var offsets = [[-300, -480, 34], [310, -430, 32], [-290, 470, 34], [300, 480, 32]];
  if (accentPaths && accentPaths.length) {
    for (var i = 0; i < Math.min(4, accentPaths.length); i++) {
      var off = offsets[i];
      var subL = rpAddClip(comp, impFn, "BentoZ_Sub_" + i, accentPaths[i], tIn + i * 0.05, tOut, 0, false);
      subL.property("Transform").property("Position").setValue([comp.width * 0.5 + off[0], comp.height * 0.5 + off[1]]);
      var scSub = subL.property("Transform").property("Scale");
      scSub.setValue([off[2], off[2]]);
      try {
        var bSub = subL.Effects.addProperty("ADBE Gaussian Blur 2");
        bSub.property("Blurriness").setValueAtTime(tIn + 0.15, 0);
        bSub.property("Blurriness").setValueAtTime(tIn + 0.45, 16);
      } catch (e2) {}
      created.push(subL);
    }
  }

  var hero = rpAddClip(comp, impFn, "BentoZ_HeroCard", heroCardPath, tIn, tOut, 0, false);
  var hsc = hero.property("Transform").property("Scale");
  var k1 = hsc.addKey(tIn); hsc.setValueAtKey(k1, [48, 48]);
  var k2 = hsc.addKey(tIn + 0.36); hsc.setValueAtKey(k2, [74, 74]);
  rpEaseKey(hsc, k1, 18, 92);
  var matte = rpMakeRoundedShape(comp, "BentoZ_HeroMatte", comp.width * 0.5, comp.height * 0.5, Math.round(comp.width * 0.72), Math.round(comp.height * 0.56), 36, [1, 1, 1, 1], 100, [1, 1, 1, 1], 0, 0, tIn, tOut);
  matte.enabled = false;
  matte.moveBefore(hero);
  hero.setTrackMatte(matte, TrackMatteType.ALPHA);
  created.push(hero);
  return created;
}

// 11. HUD Spec & Hairline Anchor (Zero Heavy Boxes: 1-2px hairline + Chromium RTL PNG overlay)
function rpHudSpecAndScramble(comp, impFn, labelPngPath, xPx, yPx, tIn, tOut, accentHex) {
  if (!comp) return null;
  var x = (typeof xPx === "number") ? xPx : 540;
  var y = (typeof yPx === "number") ? yPx : 1560;
  var rule = comp.layers.addShape();
  rule.name = "HUD_Hairline";
  rule.inPoint = tIn; rule.outPoint = tOut;
  var g = rule.property("Contents").addProperty("ADBE Vector Group");
  var pathProp = g.property("Contents").addProperty("ADBE Vector Shape - Group");
  var sh = new Shape();
  sh.vertices = [[-220, 0], [220, 0]];
  sh.closed = false;
  pathProp.property("Path").setValue(sh);
  var st = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
  st.property("Color").setValue(rpHexToRgb01(accentHex || "#FFFFFF"));
  st.property("Stroke Width").setValue(2);
  st.property("Opacity").setValue(55);
  rule.property("Transform").property("Position").setValue([x, y]);
  var rsc = rule.property("Transform").property("Scale");
  rsc.setValueAtTime(tIn, [0, 100]);
  rsc.setValueAtTime(tIn + 0.24, [100, 100]);

  if (labelPngPath) {
    var L = comp.layers.add(impFn(labelPngPath));
    L.inPoint = tIn; L.outPoint = tOut;
    L.property("Transform").property("Position").setValue([x, y - 52]);
    var lop = L.property("Transform").property("Opacity");
    lop.setValueAtTime(tIn, 0);
    lop.setValueAtTime(tIn + 0.16, 100);
    lop.setValueAtTime(tOut - 0.14, 100);
    lop.setValueAtTime(tOut, 0);
    return { rule: rule, label: L };
  }
  return { rule: rule, label: null };
}

// 12. Posterize Chop Beat (12fps tactile stop-motion pulse, inspired by REF-03_003)
function rpPosterizeChopBeat(layer, tIn, tOut, targetFps) {
  if (!layer) return;
  try {
    var pz = layer.Effects.addProperty("ADBE Posterize Time");
    pz.property("Frame Rate").setValue((typeof targetFps === "number") ? targetFps : 12);
  } catch (e) {}
}

// 13. Seamless Loop Bridge (Cross-opacity/brightness envelope closing final frames to opening framing)
function rpSeamlessLoopBridge(layerFirst, layerLast, compDur, bridgeDur) {
  var d = (typeof bridgeDur === "number") ? bridgeDur : 0.24;
  if (layerLast) {
    var op = layerLast.property("Transform").property("Opacity");
    op.setValueAtTime(compDur - d, 100);
    op.setValueAtTime(compDur, 0);
  }
  if (layerFirst) {
    var op0 = layerFirst.property("Transform").property("Opacity");
    op0.setValueAtTime(0, 75);
    op0.setValueAtTime(0.18, 100);
  }
}

// 14. MotionKit Behavior Layering (IN / OUT / LOOP elastic/overshoot/breath stack)
function rpApplyMotionBehavior(layer, mode, tIn, tOut) {
  if (!layer) return;
  if (mode === "IN_ELASTIC") {
    var sc = layer.property("Transform").property("Scale");
    var b = sc.value;
    var k1 = sc.addKey(tIn); sc.setValueAtKey(k1, [b[0] * 0.86, b[1] * 0.86]);
    var k2 = sc.addKey(tIn + 0.18); sc.setValueAtKey(k2, [b[0] * 1.05, b[1] * 1.05]);
    var k3 = sc.addKey(tIn + 0.30); sc.setValueAtKey(k3, [b[0], b[1]]);
    rpEaseKey(sc, k1, 20, 90); rpEaseKey(sc, k2, 85, 65);
  } else if (mode === "LOOP_BREATH") {
    rpAppleBreath(layer, tIn, tOut, 100, 106);
  } else if (mode === "OUT_SNAP") {
    var op = layer.property("Transform").property("Opacity");
    op.setValueAtTime(Math.max(tIn, tOut - 0.16), 100);
    op.setValueAtTime(tOut, 0);
  }
}
