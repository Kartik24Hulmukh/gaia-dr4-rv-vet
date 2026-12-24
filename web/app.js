/* gaia-dr4-rv-vet — zero-signup client-side verifier ("Software that shows its work") */

const CDN_BASE = "https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/";
const ESA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync";
const DATA_VERSION = "0.1.9";
const UINT64_MAX = (1n << 64n) - 1n;

// Exact IAU 2015 nominal physical constants
const GM_SUN_M3_S2 = 1.3271244e20;
const GM_JUP_M3_S2 = 1.2668653e17;
const SEC_PER_JULIAN_YEAR = 365.25 * 86400;
const M_SUN_OVER_M_JUP = GM_SUN_M3_S2 / GM_JUP_M3_S2;
const K1_PREFACTOR_MS =
  Math.pow((2 * Math.PI) / SEC_PER_JULIAN_YEAR, 1 / 3) *
  GM_JUP_M3_S2 /
  Math.pow(GM_SUN_M3_S2, 2 / 3);

const ANCHORS = [
  "4879850208590379904", // HD 31560 (#1 pt-est & TI_8D cov)
  "5038817840251308288", // HD 9540 (#2, e=0.662)
  "1491634483976350720", // TOI-1416 (EC; 2.95σ cov-hidable)
  "31251045334952960",   // HIP 14614
  "2359289449102200192", // HIP 4801 (giant)
  "3804464717784239488", // Sparse periastron hiding (Δχ²≤-7.82 cov)
];

const state = {
  summary: null,
  census: [],
  epochs: {},
  covStress: {},
  killed: [],
  companions: [],
  regionMap: {},
  selected: null,
  useNominalCurve: false,
  censusFilter: "all",
  tableFilter: "refuted_3sig",
  tableSearch: "",
  sortKey: "epoch_rej_sigma",
  sortDir: -1,
};

function parseJsonBigIntSafe(rawText) {
  // Quote bare JSON integers with >= 15 digits outside string literals so IEEE-754 cannot corrupt 64-bit Gaia source_ids.
  const quoted = String(rawText).replace(
    /"(?:\\.|[^"\\])*"|(?<=^|[:\[,\s])(-?\d{15,})(?=[,\]\s}]|$)/g,
    (match, intToken) => (intToken !== undefined ? `"${intToken}"` : match)
  );
  return JSON.parse(quoted);
}

const $ = (sel) => document.querySelector(sel);
const el = (tag, attrs = {}, children = []) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, String(v));
  }
  for (const c of children) n.append(typeof c === "string" ? document.createTextNode(c) : c);
  return n;
};
const svgEl = (tag, attrs = {}) => {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  return n;
};

function fmtNum(v, d = 0) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
}

function covSigmaFromDchi2(dchi2, fallbackSigma) {
  if (dchi2 !== null && dchi2 !== undefined && Number.isFinite(Number(dchi2))) {
    return Math.sqrt(Math.max(0, Number(dchi2)));
  }
  return fallbackSigma;
}

function showStatus(msg, isError = false) {
  const box = $("#status-msg");
  box.textContent = msg;
  box.classList.toggle("error", isError);
  box.classList.remove("hidden");
}

function hideStatus() {
  $("#status-msg").classList.add("hidden");
}

const DR3_PREFIX_RE = /^(?:(?:Gaia[\s_-]*)?DR3|GDR3)(?:[\s:_-]|$)/i;
const DR4_STRIP_RE = /^(?:Gaia\s*)?DR4(?:\s*:\s*|\s+)/i;
const ID_LIKE_RE = /^(?:(?:Gaia[\s_-]*)?DR[34](?:[\s:_-]|$)|GDR3(?:[\s:_-]|$)|\d+$)/i;

function normWs(value) {
  return String(value || "").replace(/\s+/g, " ").trim();
}

function matchCensusAlias(census, raw) {
  const q = normWs(raw).toLowerCase();
  if (!q) return { match: null, partials: [], empty: true };
  for (const r of census) {
    const alias = normWs(r.alias);
    const ecId = normWs(r.gaia_ec_id);
    const known = normWs(r.known_system);
    const aliasTok = alias && alias.split("/").some((tok) => {
      const t = normWs(tok).toLowerCase();
      return t && t === q;
    });
    const knownTok = known && known.split("/").some((tok) => {
      const t = normWs(tok).toLowerCase();
      return t && t === q;
    });
    if (
      (alias && alias.toLowerCase() === q) ||
      (ecId && ecId.toLowerCase() === q) ||
      (known && known.toLowerCase() === q) ||
      aliasTok ||
      knownTok
    ) {
      return { match: r, partials: [], empty: false };
    }
  }
  const partials = [];
  const seen = new Set();
  for (const r of census) {
    const alias = normWs(r.alias);
    const ecId = normWs(r.gaia_ec_id);
    const known = normWs(r.known_system);
    if (
      (alias && alias.toLowerCase().includes(q)) ||
      (ecId && ecId.toLowerCase().includes(q)) ||
      (known && known.toLowerCase().includes(q))
    ) {
      let label = alias || ecId || known;
      if (ecId && ecId.toLowerCase() !== label.toLowerCase() && ecId.toLowerCase().includes(q)) {
        label = `${label} [${ecId}]`;
      }
      if (label && !seen.has(label)) {
        seen.add(label);
        partials.push(label);
      }
    }
  }
  return { match: null, partials, empty: false };
}

function normalizeDr4SourceId(sidStr) {
  const raw = String(sidStr).trim();
  if (DR3_PREFIX_RE.test(raw)) {
    return {
      error: "Gaia DR3 source_id rejected: DR3 and DR4 source_ids are not interchangeable. Cross-match via gaiadr4.dr3_neighbourhood first, then enter the Gaia DR4 source_id.",
    };
  }
  const clean = raw.replace(DR4_STRIP_RE, "").trim();
  if (DR3_PREFIX_RE.test(clean)) {
    return {
      error: "Gaia DR3 source_id rejected: DR3 and DR4 source_ids are not interchangeable. Cross-match via gaiadr4.dr3_neighbourhood first, then enter the Gaia DR4 source_id.",
    };
  }
  if (!/^\d{1,20}$/.test(clean)) {
    return { error: "Enter a numeric Gaia DR4 source_id (1-20 ASCII digits)." };
  }
  const sid = BigInt(clean);
  if (sid > UINT64_MAX) {
    return { error: `source_id exceeds uint64 max (${UINT64_MAX}).` };
  }
  return { clean: sid.toString(), sid };
}

function locateRegion(sidStr) {
  const norm = normalizeDr4SourceId(sidStr);
  if (norm.error) return { error: norm.error };
  const { clean, sid } = norm;
  if (sid < 0n || sid >= 12n << 59n) return { error: "source_id out of Gaia HEALPix range [0, 12 × 2^59)." };
  const bp = Number(sid >> 59n);
  const bpHex = bp.toString(16).toUpperCase();
  const rem = sid - (BigInt(bp) << 59n);
  const keys = Object.keys(state.regionMap);
  const maxLen = keys.length ? Math.max(...keys.map((k) => k.length)) : 7;
  for (let len = maxLen; len >= 1; len--) {
    const subLen = len - 1;
    const sh = BigInt(59 - 2 * subLen);
    if (sh < 0n) continue;
    const subVal = rem >> sh;
    let key = bpHex;
    if (subLen > 0) {
      const digits = [];
      let v = subVal;
      for (let i = 0; i < subLen; i++) {
        digits.push(String(v & 3n));
        v >>= 2n;
      }
      key = bpHex + digits.reverse().join("");
    }
    if (Object.prototype.hasOwnProperty.call(state.regionMap, key)) {
      const urls = state.regionMap[key].map((rel) => CDN_BASE + rel);
      const urlList = "[" + urls.map((u) => `'${u}'`).join(", ") + "]";
      const sql =
        `INSTALL httpfs; LOAD httpfs;\n` +
        `SELECT source_id, obs_time_rv, radial_velocity, radial_velocity_error, rv_validity_flag, rv_assumed_sb2\n` +
        `FROM read_parquet(${urlList})\n` +
        `WHERE source_id = ${clean};`;
      return { source_id: clean, base_pixel_hex: bpHex, region: key, urls, sql };
    }
  }
  return { error: `No CDN region prefix matched source_id ${clean} (base pixel ${bpHex}).` };
}

function keplerK1Ms(periodD, m1, m2, ecc, sinI) {
  const m2Jup = m2 * M_SUN_OVER_M_JUP;
  const eFac = Math.sqrt(Math.max(1 - ecc * ecc, 1e-6));
  return K1_PREFACTOR_MS * Math.pow(periodD / 365.25, -1 / 3) * (m2Jup * Math.abs(sinI)) * Math.pow(m1 + m2, -2 / 3) / eFac;
}

function fitPhaseAndGammaForK(pts, periodD, ecc, omegaDeg, kMs) {
  // Fit best phase offset f0 in [0, 1) and weighted intercept gamma (km/s) for a fixed Keplerian curve amplitude K (m/s).
  const valid = pts.filter((p) => p[3] === 1 && p[2] > 0);
  if (!valid.length || !(periodD > 0)) return { f0: 0, gammaKms: 0 };
  const t0 = valid[0][0];
  const e = Math.max(0, Math.min(ecc || 0, 0.999));
  const om = ((omegaDeg || 0) * Math.PI) / 180;
  const cosOm = Math.cos(om);
  const s1 = Math.sqrt(1 + e);
  const s2 = Math.sqrt(1 - e);
  const kKms = kMs / 1000;
  let wSum = 0;
  const wArr = new Array(valid.length);
  const tRel = new Array(valid.length);
  const yArr = new Array(valid.length);
  for (let i = 0; i < valid.length; i++) {
    const w = 1 / (valid[i][2] * valid[i][2]);
    wArr[i] = w;
    wSum += w;
    tRel[i] = (valid[i][0] - t0) / periodD;
    yArr[i] = valid[i][1];
  }
  let bestChi2 = Infinity;
  let bestF0 = 0;
  let bestGamma = 0;
  const nGrid = 400;
  for (let g = 0; g < nGrid; g++) {
    const f0 = g / nGrid;
    let gam = 0;
    const res = new Array(valid.length);
    for (let i = 0; i < valid.length; i++) {
      const E = solveKepler(2 * Math.PI * (tRel[i] - f0), e);
      const nu = 2 * Math.atan2(s1 * Math.sin(0.5 * E), s2 * Math.cos(0.5 * E));
      const r = yArr[i] - kKms * (Math.cos(nu + om) + e * cosOm);
      res[i] = r;
      gam += wArr[i] * r;
    }
    gam /= wSum;
    let chi2 = 0;
    for (let i = 0; i < valid.length; i++) {
      const d = res[i] - gam;
      chi2 += wArr[i] * d * d;
    }
    if (chi2 < bestChi2) {
      bestChi2 = chi2;
      bestF0 = f0;
      bestGamma = gam;
    }
  }
  return { f0: bestF0, gammaKms: bestGamma };
}

function solveKepler(meanAnomaly, ecc) {
  const e = Math.max(0, Math.min(ecc, 0.999));
  let M = meanAnomaly % (2 * Math.PI);
  if (M < 0) M += 2 * Math.PI;
  let E = e > 0.8 ? (M < Math.PI ? Math.min(M + 0.85 * e, Math.PI) : Math.max(M - 0.85 * e, Math.PI)) : M;
  for (let i = 0; i < 40; i++) {
    const step = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
    E -= step;
    if (Math.abs(step) < 1e-12) break;
  }
  return E;
}

function keplerRvMs(phase, kMs, ecc, omegaDeg, f0 = 0) {
  const e = Math.max(0, Math.min(ecc || 0, 0.999));
  const E = solveKepler(2 * Math.PI * (phase - f0), e);
  const nu = 2 * Math.atan2(Math.sqrt(1 + e) * Math.sin(0.5 * E), Math.sqrt(1 - e) * Math.cos(0.5 * E));
  const om = ((omegaDeg || 0) * Math.PI) / 180;
  return kMs * (Math.cos(nu + om) + e * Math.cos(om));
}

function minSinI3Sig(inc, err) {
  const lo = inc - 3 * err;
  const hi = inc + 3 * err;
  if (lo <= 0 || hi >= 180) return 0;
  return Math.min(Math.abs(Math.sin((lo * Math.PI) / 180)), Math.abs(Math.sin((hi * Math.PI) / 180)));
}

function verdictMeta(status) {
  if (status === "refuted_3sig") return { cls: "badge-refuted", label: "DISCREPANT (3σ i)" };
  if (status === "nominal_only") return { cls: "badge-nominal", label: "NOMINAL FLAG" };
  if (status === "face_on_unconstrained") return { cls: "badge-neutral", label: "FACE-ON (sin i → 0)" };
  if (status === "rv_variable") return { cls: "badge-ok", label: "RV VARIABLE (CONSISTENT)" };
  return { cls: "badge-neutral", label: "UNFLAGGED (CONST)" };
}

function hideTip() {
  $("#tooltip").classList.add("hidden");
}

function showTip(evt, lines) {
  const tip = $("#tooltip");
  tip.replaceChildren();
  lines.forEach((ln, i) => {
    const row = el("div", { class: i === 0 ? "mono" : "", text: ln });
    if (i === 0) row.style.fontWeight = "600";
    else row.style.color = "#b9b5aa";
    tip.append(row);
  });
  tip.classList.remove("hidden");
  const x = Math.min(evt.clientX + 14, window.innerWidth - 275);
  const y = Math.min(evt.clientY + 14, window.innerHeight - 100);
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}

function renderPhasePlot(rec) {
  const wrap = $("#phase-plot-wrap");
  wrap.replaceChildren();
  const W = 680, H = 310;
  const pad = { l: 64, r: 20, t: 22, b: 44 };
  const iw = W - pad.l - pad.r;
  const ih = H - pad.t - pad.b;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Phase-folded RV plot for ${rec.source_id}` });

  const ep = state.epochs[rec.source_id];
  const kCurve = state.useNominalCurve ? rec.two_k1_nom_ms / 2 : rec.two_k1_3sig_ms / 2;
  const eccCurve = ep?.ecc ?? rec.ecc ?? 0;
  const omCurve = ep?.arg_periastron_deg ?? rec.arg_periastron_deg ?? 0;
  let f0Curve = ep?.fixw_best_f0 ?? 0;
  let gammaCurve = ep?.fixw_gamma_kms ?? ep?.gamma_kms ?? 0;
  // Nominal-curve toggle refits its own phase & intercept instead of reusing the 3σ floor fit
  if (ep && ep.pts.length > 0 && state.useNominalCurve) {
    const refit = fitPhaseAndGammaForK(ep.pts, ep.period_d, eccCurve, omCurve, kCurve);
    f0Curve = refit.f0;
    gammaCurve = refit.gammaKms;
  }
  const curveVals = [];
  for (let i = 0; i <= 200; i++) {
    const ph = i / 200;
    curveVals.push([ph, keplerRvMs(ph, kCurve, eccCurve, omCurve, f0Curve)]);
  }
  const peakCurve = Math.max(...curveVals.map((p) => Math.abs(p[1])), kCurve);
  const yMax = Math.max(peakCurve * 1.24, rec.rv_amp_ms * 0.9, 500);
  const sx = (ph) => pad.l + ph * iw;
  const sy = (rvMs) => pad.t + ih * (0.5 - rvMs / (2 * yMax));

  // Grid lines
  [-1, -0.5, 0, 0.5, 1].forEach((frac) => {
    const v = frac * yMax;
    svg.append(svgEl("line", { x1: pad.l, x2: W - pad.r, y1: sy(v), y2: sy(v), stroke: frac === 0 ? "#3f3d37" : "#1f1e1b", "stroke-width": frac === 0 ? 1 : 0.8, "stroke-dasharray": frac === 0 ? "3 3" : "" }));
    const lbl = svgEl("text", { x: pad.l - 8, y: sy(v) + 4, fill: "#938e83", "font-size": 10.5, "text-anchor": "end", "font-family": "JetBrains Mono, monospace" });
    lbl.textContent = frac === 0 ? "0" : `${v > 0 ? "+" : ""}${Math.round(v)}`;
    svg.append(lbl);
  });
  [0, 0.25, 0.5, 0.75, 1].forEach((ph) => {
    svg.append(svgEl("line", { x1: sx(ph), x2: sx(ph), y1: pad.t, y2: H - pad.b, stroke: "#1f1e1b", "stroke-width": 0.8 }));
    const lbl = svgEl("text", { x: sx(ph), y: H - pad.b + 16, fill: "#938e83", "font-size": 10.5, "text-anchor": "middle", "font-family": "JetBrains Mono, monospace" });
    lbl.textContent = ph.toFixed(2);
    svg.append(lbl);
  });

  // True eccentric Keplerian curve using real DR4 arg_periastron
  const pts = curveVals.map(([ph, val]) => `${sx(ph).toFixed(1)},${sy(val).toFixed(1)}`);
  svg.append(svgEl("polyline", { fill: "none", stroke: "#ef4444", "stroke-width": 2, "stroke-dasharray": "6 4", points: pts.join(" ") }));

  if (ep && ep.pts.length > 0) {
    const firstValid = ep.pts.find((p) => p[3] === 1) || ep.pts[0];
    const t0 = firstValid[0];
    const P = ep.period_d;
    const gamma = gammaCurve;
    ep.pts.forEach(([t, rv, err, valid]) => {
      const ph = (((t - t0) / P) % 1 + 1) % 1;
      const dy = (rv - gamma) * 1000;
      const eMs = err * 1000;
      const cx = sx(ph);
      svg.append(svgEl("line", { x1: cx, x2: cx, y1: sy(Math.max(-yMax, dy - eMs)), y2: sy(Math.min(yMax, dy + eMs)), stroke: valid ? "#6b675e" : "#f59e0b", "stroke-width": 1.1 }));
      const dot = svgEl("circle", { cx, cy: sy(Math.max(-yMax, Math.min(yMax, dy))), r: 3.6, fill: valid ? "#f1efe9" : "#f59e0b", stroke: "#0d0d0c", "stroke-width": 0.7 });
      dot.addEventListener("mousemove", (e) => showTip(e, [`phase ${ph.toFixed(3)} · t=${t.toFixed(2)} d`, `ΔRV = ${dy >= 0 ? "+" : ""}${dy.toFixed(0)} ± ${eMs.toFixed(0)} m/s`, valid ? "valid transit" : "flagged invalid"]));
      dot.addEventListener("mouseleave", hideTip);
      svg.append(dot);
    });
  } else {
    // Summary-only band for non-24 stars (honest boundary: never fake epochs!)
    const halfBand = rec.rv_amp_ms / 2;
    svg.append(svgEl("rect", { x: pad.l, y: sy(halfBand), width: iw, height: Math.max(4, sy(-halfBand) - sy(halfBand)), fill: "rgba(241, 239, 233, 0.14)", stroke: "rgba(241, 239, 233, 0.45)", "stroke-width": 1 }));
    const note = svgEl("text", { x: pad.l + 12, y: sy(halfBand) - 7, fill: "#b9b5aa", "font-size": 10.5, "font-family": "Archivo, sans-serif" });
    note.textContent = `Summary-only observed span ±${Math.round(halfBand)} m/s (use Shard Locator below to stream real epochs via DuckDB)`;
    svg.append(note);
  }

  // Axis labels
  const xl = svgEl("text", { x: pad.l + iw / 2, y: H - 10, fill: "#b9b5aa", "font-size": 11.5, "text-anchor": "middle", "font-family": "Archivo, sans-serif" });
  xl.textContent = `Orbital phase folded at P = ${fmtNum(rec.period_d, 2)} d`;
  svg.append(xl);

  const yl = svgEl("text", { x: 16, y: pad.t + ih / 2, fill: "#b9b5aa", "font-size": 11.5, "text-anchor": "middle", transform: `rotate(-90 16 ${pad.t + ih / 2})`, "font-family": "Archivo, sans-serif" });
  yl.textContent = "ΔRV (m/s)";
  svg.append(yl);

  wrap.append(svg);
}

function clearSelectedStar(sid, reason) {
  state.selected = null;
  $("#plot-title").textContent = sid ? `Gaia DR4 ${sid} — not loaded` : "No star loaded";
  $("#plot-subtitle").textContent = reason || "Lookup did not return a loaded verification record.";
  const badge = $("#verdict-badge");
  badge.className = "badge";
  badge.textContent = "UNLOADED";
  const dlBtn = $("#download-receipt-btn");
  if (dlBtn) dlBtn.disabled = true;
  const tgBtn = $("#toggle-curve-btn");
  if (tgBtn) tgBtn.disabled = true;
  const cpBtn = $("#copy-sql-btn");
  if (cpBtn) cpBtn.disabled = true;
  const wrap = $("#phase-plot-wrap");
  if (wrap) {
    wrap.replaceChildren(el("div", {
      class: "empty-plot-note",
      style: "padding:2rem 1.25rem;text-align:center;color:var(--ink-muted);font-size:0.9rem;line-height:1.5",
      text: sid
        ? `No curve loaded for DR4 ${sid}. Use the Shard Locator below or run 'gaia-dr4-rv-vet check ${sid}' locally.`
        : "No curve loaded.",
    }));
  }
  const kvGrid = $("#kv-grid");
  if (kvGrid) kvGrid.replaceChildren();
  const cl = $("#cond-list");
  if (cl) cl.replaceChildren();
  const ext = $("#ext-note");
  if (ext) ext.textContent = reason || "";
  document.querySelectorAll("#preset-row .chip").forEach((b) => b.classList.remove("active"));
  document.querySelectorAll("#flagged-tbody tr").forEach((tr) => tr.classList.remove("selected"));
}

function selectStar(rec, updateShard = true) {
  state.selected = rec;
  const dlBtn = $("#download-receipt-btn");
  if (dlBtn) dlBtn.disabled = false;
  const tgBtn = $("#toggle-curve-btn");
  if (tgBtn) tgBtn.disabled = false;
  const cpBtn = $("#copy-sql-btn");
  if (cpBtn) cpBtn.disabled = false;
  const vm = verdictMeta(rec.status);
  $("#plot-title").textContent = rec.alias ? `${rec.alias}${rec.spec_type ? " (" + rec.spec_type + ")" : ""}` : `Gaia DR4 ${rec.source_id}`;
  $("#plot-subtitle").textContent = `DR4 ${rec.source_id} · ${rec.sol_type} · P = ${fmtNum(rec.period_d, 2)} d · e = ${fmtNum(rec.ecc, 3)}`;
  const badge = $("#verdict-badge");
  const covRec = state.covStress[rec.source_id];
  if (covRec) {
    const covSigma = covSigmaFromDchi2(covRec.min_dchi2_dm3_roche, covRec.min_sigma_dm3_roche);
    if (covRec.min_dchi2_dm3_roche < 9) {
      badge.className = "badge badge-nominal";
      badge.textContent = `COV-HIDABLE (Δχ²≤${fmtNum(covRec.min_dchi2_dm3_roche, 1)})`;
    } else if (covRec.min_dchi2_dm3_roche < 25) {
      badge.className = "badge badge-nominal";
      badge.textContent = `COV-SENSITIVE (min≤${fmtNum(covSigma, 1)}σ)`;
    } else {
      badge.className = "badge badge-refuted";
      badge.textContent = `DISCREPANT (min≤${fmtNum(covSigma, 1)}σ cov)`;
    }
  } else {
    badge.className = `badge ${vm.cls}`;
    badge.textContent = rec.epoch_rej_sigma ? `PT-EST ${fmtNum(rec.epoch_rej_sigma, 1)}σ` : vm.label;
  }

  $("#toggle-curve-btn").textContent = state.useNominalCurve ? "Show 3σ i floor curve" : "Show nominal (refit phase)";
  renderPhasePlot(rec);

  // KV receipt
  const kvs = [
    ["Predicted 2K₁,₃σᵢ", `${fmtNum(rec.two_k1_3sig_ms, 0)} m/s`],
    ["Observed rv_amp_rob", `${fmtNum(rec.rv_amp_ms, 0)} m/s`],
    ["M₂ [16th pct, nom]", `[${fmtNum(rec.m2_lo_mjup, 1)}, ${rec.m2_mjup === null || rec.m2_mjup === undefined ? "unconstrained" : fmtNum(rec.m2_mjup, 1)}] M_J`],
    ["Inclination i ± σ_i", `${fmtNum(rec.inc_deg, 1)}° ± ${fmtNum(rec.inc_err_deg, 1)}°`],
    ["DR4 RVS p_const / n", `${fmtNum(rec.rv_p, 3)} / ${rec.n_rv}`],
    ["DR3 p_const / RUWE", rec.dr3_rv_p !== null && rec.dr3_rv_p !== undefined ? `${fmtNum(rec.dr3_rv_p, 3)} / ${fmtNum(rec.dr3_ruwe, 2)}` : "not queried"],
    ["Pt-est σ (fixω / T₀ω / T₀ω+180 / free)", rec.epoch_rej_sigma_fixw !== null && rec.epoch_rej_sigma_fixw !== undefined ? `${fmtNum(rec.epoch_rej_sigma_fixw, 1)} / ${fmtNum(rec.epoch_rej_sigma_exact_t0w, 1)} / ${rec.epoch_rej_sigma_exact_t0w180 !== null && rec.epoch_rej_sigma_exact_t0w180 !== undefined ? fmtNum(rec.epoch_rej_sigma_exact_t0w180, 1) : "—"} / ${fmtNum(rec.epoch_rej_sigma_free, 1)}σ` : "—"],
    ["Cov opt Δχ² (d_M≤3, 2R_*)", covRec ? `≤${fmtNum(covRec.min_dchi2_dm3_roche, 1)} (${fmtNum(covSigmaFromDchi2(covRec.min_dchi2_dm3_roche, covRec.min_sigma_dm3_roche), 1)}σ) · e_max(2R*, nom)=${fmtNum(covRec.e_max_2rstar_nom ?? covRec.e_max_2rstar, 3)}` : "not in 24-star stress test"],
  ];
  const unknownMembership =
    rec.in_ec === null ||
    rec.k1_strict === null ||
    rec.k1_gold === null ||
    rec.bits_49_54_55 === null;
  if (unknownMembership) {
    kvs.push(["EC / strict / gold / bits", "unknown (not queried live)"]);
  }
  const kvGrid = $("#kv-grid");
  kvGrid.replaceChildren(...kvs.map(([k, v]) => el("div", { class: "kv-item" }, [el("div", { class: "kv-k", text: k }), el("div", { class: "kv-v", text: v })])));

  // 4-condition receipt
  const conds = [
    ["1. RVS classifies flat (rv_chisq_p > 0.05)", rec.rv_p > 0.05],
    ["2. Multi-cycle baseline (dur > 1.5 × P)", rec.rv_dur_d > 1.5 * rec.period_d],
    ["3. 2K₁,₃σ ≥ 1.5 × rv_amplitude_robust", rec.two_k1_3sig_ms >= 1.5 * Math.max(rec.rv_amp_ms, 1)],
    ["4. Expected multi-transit SNR₃σ ≥ 5.0", rec.snr_3sig >= 5.0],
  ];
  const cl = $("#cond-list");
  cl.replaceChildren(...conds.map(([label, ok]) => el("li", { class: "cond-item" }, [
    el("span", { text: label }),
    el("span", { class: `cond-state ${ok ? "fail" : "pass"}`, text: ok ? "TRIPPED" : "OK" }),
  ])));

  const notes = [];
  if (rec.in_ec) notes.push(`In gaia_exoplanet_candidates (${rec.gaia_ec_id}).`);
  if (rec.k1_strict) notes.push("Passes k1_a0 strict_sample=true.");
  if (unknownMembership) {
    const unkFields = [
      rec.in_ec === null ? "in_ec" : null,
      rec.k1_strict === null ? "k1_strict" : null,
      rec.k1_gold === null ? "k1_gold" : null,
      rec.bits_49_54_55 === null ? "bits_49_54_55" : null,
    ].filter(Boolean);
    notes.push(`Membership/flags (${unkFields.join(", ")}): unknown (not queried live).`);
  }
  if (rec.source_note) notes.push(`Live ESA DR4 TAP record: ${rec.source_note}`);
  if (rec.external_rv) notes.push(`Independent ground check: ${rec.external_rv}.`);
  if (covRec) notes.push(`Native space=${covRec.cov_space || "DR4"}; R_*=${fmtNum(covRec.r_star_rsun, 2)} R_sun (${covRec.r_star_src}); best d_M=${fmtNum(covRec.best_dm, 2)} at e=${fmtNum(covRec.best_ecc, 3)}, i=${fmtNum(covRec.best_inc_deg, 1)}°${covRec.best_twin_deg ? " (ω+180° twin)" : ""}${(covRec.crosses_substellar_0p08 || covRec.best_m2_msun >= 0.08) ? ` [crosses 0.08 M_sun boundary: M₂=${fmtNum(covRec.best_m2_msun, 5)} M_sun]` : ""}; rv_used=${rec.rv_used}. Optimization yields upper bounds on true global min Δχ².`);
  if (rec.bits_49_54_55) notes.push("Carries flags bits 49,54,55 (99/115 [86.1%] of Orbital vs 0/231 OrbitalAlternative — not diagnostic).");
  notes.push("Caveat: m2_lower is 16th percentile (1σ, not 3σ); RV-summary selection and epoch-RV checks share underlying Gaia RVS data.");
  $("#ext-note").textContent = notes.join(" ") || "No additional external RV note cached for this source.";

  // Highlight active anchor chip and table row
  document.querySelectorAll("#preset-row .chip").forEach((b) => b.classList.toggle("active", b.dataset.sid === rec.source_id));
  document.querySelectorAll("#flagged-tbody tr").forEach((tr) => tr.classList.toggle("selected", tr.dataset.sid === rec.source_id));

  if (updateShard) {
    $("#shard-input").value = rec.source_id;
    renderShardLocator(rec.source_id);
  }
}

function renderScatter() {
  const wrap = $("#scatter-wrap");
  wrap.replaceChildren();
  const W = 680, H = 400;
  const pad = { l: 64, r: 20, t: 18, b: 48 };
  const iw = W - pad.l - pad.r;
  const ih = H - pad.t - pad.b;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "346-orbit log-log self-consistency scatter plot" });

  const xMin = 180, xMax = 95000, yMin = 100, yMax = 95000;
  const lx = (v) => pad.l + ((Math.log10(Math.max(xMin, Math.min(xMax, v))) - Math.log10(xMin)) / (Math.log10(xMax) - Math.log10(xMin))) * iw;
  const ly = (v) => pad.t + ih - ((Math.log10(Math.max(yMin, Math.min(yMax, v))) - Math.log10(yMin)) / (Math.log10(yMax) - Math.log10(yMin))) * ih;

  // Shaded contradiction zone: y >= 1.5 x
  const zonePts = `${lx(xMin)},${ly(Math.min(yMax, 1.5 * xMin))} ${lx(yMax / 1.5)},${ly(yMax)} ${lx(xMin)},${ly(yMax)}`;
  svg.append(svgEl("polygon", { points: zonePts, fill: "rgba(239,68,68,0.08)" }));

  // Grid ticks
  [200, 500, 1000, 2000, 5000, 10000, 20000, 50000].forEach((v) => {
    svg.append(svgEl("line", { x1: lx(v), x2: lx(v), y1: pad.t, y2: H - pad.b, stroke: "#1c1b18", "stroke-width": 0.7 }));
    if ([200, 1000, 5000, 20000, 50000].includes(v)) {
      const t = svgEl("text", { x: lx(v), y: H - pad.b + 16, fill: "#938e83", "font-size": 10, "text-anchor": "middle", "font-family": "JetBrains Mono, monospace" });
      t.textContent = v >= 1000 ? `${v / 1000}k` : String(v);
      svg.append(t);
    }
    svg.append(svgEl("line", { x1: pad.l, x2: W - pad.r, y1: ly(v), y2: ly(v), stroke: "#1c1b18", "stroke-width": 0.7 }));
    if ([200, 1000, 5000, 20000, 50000].includes(v)) {
      const t = svgEl("text", { x: pad.l - 8, y: ly(v) + 3.5, fill: "#938e83", "font-size": 10, "text-anchor": "end", "font-family": "JetBrains Mono, monospace" });
      t.textContent = v >= 1000 ? `${v / 1000}k` : String(v);
      svg.append(t);
    }
  });

  // 1:1 and 1.5x reference lines
  svg.append(svgEl("line", { x1: lx(xMin), y1: ly(xMin), x2: lx(xMax), y2: ly(xMax), stroke: "#6b675e", "stroke-width": 1.1, "stroke-dasharray": "4 4" }));
  svg.append(svgEl("line", { x1: lx(xMin), y1: ly(1.5 * xMin), x2: lx(yMax / 1.5), y2: ly(yMax), stroke: "#dc2626", "stroke-width": 1.1, "stroke-dasharray": "2 3" }));

  const f = state.censusFilter;
  const matchFilter = (r) => {
    if (f === "all") return true;
    if (f === "refuted_3sig") return r.status === "refuted_3sig";
    if (f === "nominal") return r.status === "refuted_3sig" || r.status === "nominal_only";
    if (f === "ec") return r.status === "refuted_3sig" && r.in_ec;
    if (f === "strict") return r.status === "refuted_3sig" && r.k1_strict;
    if (f === "orbital") return r.status === "refuted_3sig" && r.sol_type === "Orbital";
    return true;
  };

  // Draw background first, refuted last
  const ordered = [...state.census].sort((a, b) => (a.status === "refuted_3sig" ? 1 : 0) - (b.status === "refuted_3sig" ? 1 : 0));
  ordered.forEach((r) => {
    const active = matchFilter(r);
    const x = lx(Math.max(r.rv_amp_ms, xMin));
    const y = ly(Math.max(r.two_k1_3sig_ms, 120));
    const color = r.status === "refuted_3sig" ? "#ef4444" : r.status === "nominal_only" ? "#f59e0b" : (r.rv_p !== null && r.rv_p <= 0.05) ? "#56b4e9" : "#6b675e";
    const rad = r.status === "refuted_3sig" ? 5.2 : r.status === "nominal_only" ? 4.3 : 3.0;
    const dot = svgEl("circle", {
      cx: x, cy: y, r: rad,
      fill: color,
      "fill-opacity": active ? (r.status === "refuted_3sig" ? 0.95 : 0.62) : 0.08,
      stroke: r.status === "refuted_3sig" && r.k1_strict ? "#f1efe9" : r.status === "refuted_3sig" && r.in_ec ? "#fde047" : "none",
      "stroke-width": r.status === "refuted_3sig" ? 1.5 : 0,
      style: "cursor:pointer",
    });
    dot.addEventListener("mousemove", (e) => showTip(e, [
      r.alias || `DR4 ${r.source_id}`,
      `${r.sol_type} · P=${fmtNum(r.period_d, 1)}d · M2=${fmtNum(r.m2_mjup, 1)} MJ`,
      `2K1,3σ=${fmtNum(r.two_k1_3sig_ms, 0)} vs ${fmtNum(r.rv_amp_ms, 0)} m/s`,
      r.epoch_rej_sigma ? `Pt-est ${fmtNum(r.epoch_rej_sigma, 1)}σ · Cov opt≤${r.cov_min_dchi2_dm3_roche !== null && r.cov_min_dchi2_dm3_roche !== undefined ? fmtNum(covSigmaFromDchi2(r.cov_min_dchi2_dm3_roche, r.cov_min_sigma_dm3_roche), 1) : (r.cov_min_sigma_dm3_roche ?? "?")}σ` : `p_const=${fmtNum(r.rv_p, 3)}`,
    ]));
    dot.addEventListener("mouseleave", hideTip);
    dot.addEventListener("click", () => {
      selectStar(r);
      $("#checker").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    svg.append(dot);
  });

  // Labels for top 2 anchors
  [["5038817840251308288", "HD 9540", -44, -14], ["4879850208590379904", "HD 31560", 10, -14], ["1491634483976350720", "TOI-1416", 10, 14]].forEach(([sid, txt, dx, dy]) => {
    const r = state.census.find((x) => x.source_id === sid);
    if (!r) return;
    const t = svgEl("text", { x: lx(r.rv_amp_ms) + dx, y: ly(r.two_k1_3sig_ms) + dy, fill: "#f1efe9", "font-size": 10, "font-weight": 600, "font-family": "Archivo, sans-serif" });
    t.textContent = txt;
    svg.append(t);
  });

  const xl = svgEl("text", { x: pad.l + iw / 2, y: H - 12, fill: "#b9b5aa", "font-size": 11.5, "text-anchor": "middle", "font-family": "Archivo, sans-serif" });
  xl.textContent = "Observed Gaia DR4 rv_amplitude_robust (m/s)";
  svg.append(xl);
  const yl = svgEl("text", { x: 16, y: pad.t + ih / 2, fill: "#b9b5aa", "font-size": 11.5, "text-anchor": "middle", transform: `rotate(-90 16 ${pad.t + ih / 2})`, "font-family": "Archivo, sans-serif" });
  yl.textContent = "Worst-case predicted 2K₁,₃σ (m/s)";
  svg.append(yl);
  wrap.append(svg);
}

function renderTiers() {
  const cen = state.census;
  const countTier = (pred) => {
    const sub = cen.filter(pred);
    return {
      den: sub.length,
      nom: sub.filter((r) => r.status === "refuted_3sig" || r.status === "nominal_only").length,
      r3: sub.filter((r) => r.status === "refuted_3sig").length,
    };
  };
  const tAll = countTier(() => true);
  const tAlt = countTier((r) => r.sol_type === "OrbitalAlternative");
  const tOrb = countTier((r) => r.sol_type === "Orbital");
  const tStr = countTier((r) => Boolean(r.k1_strict));
  const tEc = countTier((r) => Boolean(r.in_ec));
  const tGold = countTier((r) => Boolean(r.k1_gold));
  const tiers = [
    [`Total audited (${tAll.den})`, tAll.nom, tAll.r3, tAll.den],
    [`OrbitalAlternative (${tAlt.den})`, tAlt.nom, tAlt.r3, tAlt.den],
    [`Orbital (${tOrb.den})`, tOrb.nom, tOrb.r3, tOrb.den],
    [`k1_a0 strict_sample (${tStr.den})`, tStr.nom, tStr.r3, tStr.den],
    [`Exoplanet candidates (${tEc.den})`, tEc.nom, tEc.r3, tEc.den],
    [`k1_a0 gold_sample (P≥300 d, OrbitalAlt only)`, tGold.nom, tGold.r3, tAll.den || 1],
  ];
  const maxPct = 13;
  $("#tier-list").replaceChildren(...tiers.map(([label, nom, r3, den]) => {
    const pNom = den > 0 ? (100 * nom) / den : 0;
    const p3 = den > 0 ? (100 * r3) / den : 0;
    return el("div", {}, [
      el("div", { class: "tier-row-head" }, [
        el("span", { text: label }),
        el("span", { class: "mono", style: "color:var(--ink-secondary)", text: nom === 0 ? `0 / ${den}` : `${r3} (${p3.toFixed(1)}%) · ${nom} nom` }),
      ]),
      el("div", { class: "tier-track" }, [
        el("div", { class: "tier-bar-nom", style: `width:${Math.min(100, (pNom / maxPct) * 100)}%` }),
        el("div", { class: "tier-bar-3s", style: `width:${Math.min(100, (p3 / maxPct) * 100)}%` }),
      ]),
    ]);
  }));
}

function renderTable() {
  const q = state.tableSearch.trim().toLowerCase();
  let rows = state.census.filter((r) => {
    if (state.tableFilter === "refuted_3sig") return r.status === "refuted_3sig";
    return r.status === "refuted_3sig" || r.status === "nominal_only";
  });
  if (q) {
    rows = rows.filter((r) => `${r.source_id} ${r.alias} ${r.gaia_ec_id} ${r.sol_type}`.toLowerCase().includes(q));
  }
  const k = state.sortKey;
  rows.sort((a, b) => {
    const av = a[k] ?? -1e9;
    const bv = b[k] ?? -1e9;
    if (typeof av === "string") return state.sortDir * av.localeCompare(String(bv));
    return state.sortDir * (Number(av) - Number(bv));
  });
  const tbody = $("#flagged-tbody");
  tbody.replaceChildren(...rows.map((r) => {
    const tags = [];
    if (r.in_ec) tags.push(el("span", { class: "badge badge-nominal", text: "EC" }));
    if (r.k1_strict) tags.push(el("span", { class: "badge badge-refuted", text: "strict" }));
    if (r.status === "nominal_only") tags.push(el("span", { class: "badge badge-neutral", text: "nom" }));
    const tr = el("tr", { "data-sid": r.source_id, class: state.selected && state.selected.source_id === r.source_id ? "selected" : "" }, [
      el("td", {}, [
        el("div", { class: "mono", style: "font-size:0.78rem", text: r.source_id }),
        r.alias ? el("div", { style: "font-size:0.74rem;color:var(--ink-muted)", text: r.alias }) : "",
      ]),
      el("td", { text: r.sol_type === "OrbitalAlternative" ? "OrbitalAlt" : r.sol_type }),
      el("td", { class: "num", text: fmtNum(r.period_d, 2) }),
      el("td", { class: "num", text: fmtNum(r.m2_mjup, 1) }),
      el("td", { class: "num", text: fmtNum(r.two_k1_3sig_ms, 0) }),
      el("td", { class: "num", text: fmtNum(r.rv_amp_ms, 0) }),
      el("td", { class: "num", style: r.epoch_rej_sigma ? (r.cov_min_dchi2_dm3_roche !== null && r.cov_min_dchi2_dm3_roche < 9 ? "color:#fde047;font-weight:600" : r.cov_min_dchi2_dm3_roche !== null && r.cov_min_dchi2_dm3_roche < 25 ? "color:#fbbf24;font-weight:600" : "color:#fca5a5;font-weight:600") : "", text: r.epoch_rej_sigma ? `${fmtNum(r.epoch_rej_sigma, 1)} / ≤${r.cov_min_dchi2_dm3_roche !== null && r.cov_min_dchi2_dm3_roche !== undefined ? fmtNum(covSigmaFromDchi2(r.cov_min_dchi2_dm3_roche, r.cov_min_sigma_dm3_roche), 1) : (r.cov_min_sigma_dm3_roche !== null && r.cov_min_sigma_dm3_roche !== undefined ? fmtNum(r.cov_min_sigma_dm3_roche, 1) : "—")}σ` : `~${fmtNum(r.snr_nom, 0)}σ` }),
      el("td", { class: "num", text: r.dr3_rv_p !== null && r.dr3_rv_p !== undefined ? fmtNum(r.dr3_rv_p, 3) : "—" }),
      el("td", {}, [el("div", { style: "display:flex;gap:0.28rem;flex-wrap:wrap" }, tags)]),
    ]);
    tr.addEventListener("click", () => {
      selectStar(r);
      $("#checker").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    return tr;
  }));
}

function renderShardLocator(sidStr) {
  const res = locateRegion(sidStr);
  const meta = $("#shard-meta");
  const sqlEl = $("#shard-sql");
  if (res.error) {
    meta.replaceChildren(el("div", { class: "kv-item", style: "grid-column:1/-1;color:#fca5a5", text: res.error }));
    sqlEl.textContent = "";
    return;
  }
  meta.replaceChildren(
    el("div", { class: "kv-item" }, [el("div", { class: "kv-k", text: "Base HEALPix pixel (sid >> 59)" }), el("div", { class: "kv-v", text: `0x${res.base_pixel_hex}` })]),
    el("div", { class: "kv-item" }, [el("div", { class: "kv-k", text: "ESA CDN region prefix" }), el("div", { class: "kv-v", text: `region=${res.region} (${res.urls.length} shard${res.urls.length > 1 ? "s" : ""})` })]),
  );
  sqlEl.textContent = res.sql;
}

async function queryLiveESA(rawId) {
  const norm = normalizeDr4SourceId(rawId);
  if (norm.error) {
    showStatus(norm.error, true);
    return;
  }
  const clean = norm.clean;
  const btn = $("#live-tap-btn");
  btn.disabled = true;
  btn.textContent = "Querying ESA…";
  showStatus(`Querying gea.esac.esa.int live for DR4 ${clean}…`);
  const adql = `SELECT TOP 20 o.source_id, o.solution_type, o.period, o.eccentricity, o.arg_periastron, o.inclination, o.inclination_error, o.rv_used, o.significance, m.combination_method, m.m1, m.m2, m.m2_lower, r.rv_nb_transits, r.rv_amplitude_robust, r.rv_mean_of_errors_robust, r.rv_chisq_pvalue, r.rv_time_duration FROM gaiadr4.nss_two_body_orbit o JOIN gaiadr4.nss_masses m ON o.source_id=m.source_id JOIN gaiadr4.all_source_rvs r ON o.source_id=r.source_id WHERE o.source_id=${clean} AND o.solution_type LIKE 'Orbital%' ORDER BY o.significance DESC`;
  try {
    const url = `${ESA_TAP}?REQUEST=doQuery&LANG=ADQL&FORMAT=json&QUERY=${encodeURIComponent(adql)}`;
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`ESA TAP returned HTTP ${resp.status}`);
    const rawText = await resp.text();
    const j = parseJsonBigIntSafe(rawText);
    if (!j.data || !j.data.length) {
      const msg = `No Orbital/OrbitalAlternative + nss_masses + all_source_rvs row found for DR4 ${clean} (note: nss_two_body_orbit_supp is not queried live). Use the Shard Locator below to inspect raw epoch RVs directly.`;
      clearSelectedStar(clean, msg);
      showStatus(msg, true);
      renderShardLocator(clean);
      $("#shard-input").value = clean;
      return;
    }
    const cols = j.metadata.map((m) => m.name);
    const allRows = j.data.map((d) => Object.fromEntries(cols.map((c, i) => [c, d[i]])));
    // Prefer combination_method = 'ORBITAL_M1' when dual-mass rows exist, then highest significance
    allRows.sort((a, b) => {
      const aPref = a.combination_method === "ORBITAL_M1" ? 1 : 0;
      const bPref = b.combination_method === "ORBITAL_M1" ? 1 : 0;
      if (bPref !== aPref) return bPref - aPref;
      const aSig = Number.isFinite(Number(a.significance)) ? Number(a.significance) : -Infinity;
      const bSig = Number.isFinite(Number(b.significance)) ? Number(b.significance) : -Infinity;
      return bSig - aSig;
    });
    const row = allRows[0];
    const combMethod = typeof row.combination_method === "string" && row.combination_method.trim() ? row.combination_method.trim() : null;
    const requireFinite = (name, allowZero = true, allowNegative = false) => {
      const v = row[name];
      if (v === null || v === undefined || v === "" || typeof v === "boolean") {
        throw new Error(`Required ESA TAP field '${name}' is missing/null.`);
      }
      const n = Number(v);
      if (!Number.isFinite(n)) throw new Error(`Required ESA TAP field '${name}' is non-finite.`);
      if (!allowNegative && n < 0) throw new Error(`Required ESA TAP field '${name}' must be non-negative.`);
      if (!allowZero && n === 0) throw new Error(`Required ESA TAP field '${name}' must be non-zero.`);
      return n;
    };
    const pD = requireFinite("period", false, false);
    const m1 = requireFinite("m1", false, false);
    const rawM2 = row.m2;
    const m2 = rawM2 === null || rawM2 === undefined || rawM2 === "" ? null : requireFinite("m2", false, false);
    const m2Lo = requireFinite("m2_lower", false, false);
    if (m2 !== null && m2Lo > m2) throw new Error("Required ESA TAP field 'm2_lower' exceeds 'm2'.");
    const nRv = requireFinite("rv_nb_transits", false, false);
    if (!Number.isInteger(nRv)) throw new Error("Required ESA TAP field 'rv_nb_transits' must be a positive integer.");
    const rvAmp = requireFinite("rv_amplitude_robust", true, false) * 1000;
    const rvErr = requireFinite("rv_mean_of_errors_robust", true, false) * 1000;
    const rvP = requireFinite("rv_chisq_pvalue", true, false);
    if (rvP > 1) throw new Error("Required ESA TAP field 'rv_chisq_pvalue' must be in [0, 1].");
    const rvDur = requireFinite("rv_time_duration", true, false);
    const solType = typeof row.solution_type === "string" && row.solution_type.trim() ? row.solution_type.trim() : "";
    if (!solType) throw new Error("Required ESA TAP field 'solution_type' is missing/empty.");
    const ecc = row.eccentricity === null || row.eccentricity === undefined || row.eccentricity === "" ? 0 : Number(row.eccentricity);
    if (!Number.isFinite(ecc) || ecc < 0 || ecc >= 1) {
      throw new Error("ESA TAP field 'eccentricity' must be finite and in [0, 1).");
    }
    const argPeri = row.arg_periastron === null || row.arg_periastron === undefined || row.arg_periastron === "" ? null : Number(row.arg_periastron);
    if (argPeri !== null && !Number.isFinite(argPeri)) {
      throw new Error("ESA TAP field 'arg_periastron' is non-finite.");
    }
    const inc = requireFinite("inclination", true, true);
    const iErr = requireFinite("inclination_error", true, false);
    const sigVal = row.significance === null || row.significance === undefined || row.significance === "" ? 0 : Number(row.significance);
    if (!Number.isFinite(sigVal)) throw new Error("ESA TAP field 'significance' is non-finite.");
    if (row.source_id === null || row.source_id === undefined || row.source_id === "") {
      throw new Error("Required ESA TAP field 'source_id' is missing/null.");
    }
    const rowSid = String(row.source_id);
    if (rowSid !== clean) {
      throw new Error(`ESA TAP source_id mismatch (requested ${clean}, received ${rowSid}).`);
    }
    const s3 = minSinI3Sig(inc, iErr);
    const kNom = keplerK1Ms(pD, m1, m2Lo, ecc, Math.sin((inc * Math.PI) / 180));
    const k3s = keplerK1Ms(pD, m1, m2Lo, ecc, s3);
    const snrNom = (kNom / Math.SQRT2) * Math.sqrt(nRv) / Math.max(rvErr, 50);
    const snr3s = (k3s / Math.SQRT2) * Math.sqrt(nRv) / Math.max(rvErr, 50);
    let status = rvP > 0.05 ? "rv_const_unflagged" : "rv_variable";
    if (s3 === 0) status = "face_on_unconstrained";
    if (rvP > 0.05 && rvDur > 1.5 * pD && 2 * k3s >= 1.5 * Math.max(rvAmp, 1) && snr3s >= 5) status = "refuted_3sig";
    else if (rvP > 0.05 && rvDur > 1.5 * pD && 2 * kNom >= 1.5 * Math.max(rvAmp, 1) && snrNom >= 5) status = "nominal_only";
    const massNote = combMethod ? `nss_masses combination_method=${combMethod}` : "nss_masses row selected";
    selectStar({
      source_id: clean, alias: "", gaia_ec_id: "", spec_type: "", external_rv: "",
      source_note: `Fetched live from ESA Gaia DR4 TAP (BigInt-safe JSON parse; ${massNote}; nss_two_body_orbit_supp is not queried live; EC/k1_a0/flags tables not queried live).`,
      sol_type: solType, period_d: pD, ecc, arg_periastron_deg: argPeri, inc_deg: inc, inc_err_deg: iErr, min_sin_i_3sig: s3,
      m1_msun: m1, m2_mjup: m2 !== null ? m2 * M_SUN_OVER_M_JUP : null, m2_lo_mjup: m2Lo * M_SUN_OVER_M_JUP, sig: sigVal,
      n_rv: nRv, rv_dur_d: rvDur, rv_amp_ms: rvAmp, rv_err_ms: rvErr, rv_p: rvP,
      two_k1_nom_ms: 2 * kNom, two_k1_3sig_ms: 2 * k3s, snr_nom: snrNom, snr_3sig: snr3s,
      in_ec: null, k1_strict: null, k1_gold: null, bits_49_54_55: null, status,
      combination_method: combMethod,
      grvs_mag: null, dr3_rv_p: null, dr3_ruwe: null, epoch_k_fit_ms: null, epoch_max_gap: null,
      rv_used: row.rv_used ?? null,
    });
    showStatus(`Live ESA Gaia DR4 TAP result loaded for ${clean} (${massNote}; nss_two_body_orbit_supp and EC/k1_a0/flags tables are not queried live).`);
  } catch (err) {
    const msg = `Live ESA TAP request failed (${err.message}). Common under post-DR4 load or browser CORS rules — run the DuckDB SQL or CLI 'gaia-dr4-rv-vet check ${clean}' locally.`;
    clearSelectedStar(clean, msg);
    renderShardLocator(clean);
    $("#shard-input").value = clean;
    showStatus(msg, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Query ESA TAP live";
  }
}

async function copyText(txt, btn, orig) {
  try {
    await navigator.clipboard.writeText(txt);
    btn.textContent = "Copied";
    setTimeout(() => { btn.textContent = orig; }, 1400);
  } catch {
    btn.textContent = "Copy manually";
    setTimeout(() => { btn.textContent = orig; }, 1600);
  }
}

function downloadFile(name, content, type) {
  const blob = new Blob([content], { type });
  const a = el("a", { href: URL.createObjectURL(blob), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

async function init() {
  try {
    const fetchJson = async (path) => {
      const r = await fetch(path);
      if (!r.ok) throw new Error(`${path} returned HTTP ${r.status}`);
      return r.json();
    };
    const [summary, census, epochs, covList, killed, companions, regionMap] = await Promise.all([
      fetchJson(`./data/summary.json?v=${DATA_VERSION}`),
      fetchJson(`./data/dr4_346_census.json?v=${DATA_VERSION}`),
      fetchJson(`./data/dr4_24_epochs.json?v=${DATA_VERSION}`),
      fetchJson(`./data/dr4_24_cov_stress.json?v=${DATA_VERSION}`),
      fetchJson(`./data/killed_hypotheses.json?v=${DATA_VERSION}`),
      fetchJson(`./data/companion_findings.json?v=${DATA_VERSION}`),
      fetchJson(`./data/cdn_region_map.json?v=${DATA_VERSION}`),
    ]);
    const covStress = Object.fromEntries(covList.map((r) => [String(r.source_id), r]));
    Object.assign(state, { summary, census, epochs, covStress, killed, companions, regionMap });
  } catch (err) {
    showStatus(`Failed to load local verification bundle: ${err.message}. Serve web/ over HTTP.`, true);
    return;
  }

  // Anchor chips
  const presetRow = $("#preset-row");
  ANCHORS.forEach((sid) => {
    const r = state.census.find((x) => x.source_id === sid);
    if (!r) return;
    const short = (r.alias || sid).split("/")[0].trim();
    const b = el("button", { class: "chip", type: "button", "data-sid": sid, text: short });
    b.addEventListener("click", () => { hideStatus(); selectStar(r); });
    presetRow.append(b);
  });

  // Lookup form
  $("#lookup-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const raw = $("#lookup-input").value.trim();
    if (!raw) return;
    if (DR3_PREFIX_RE.test(raw)) {
      showStatus(normalizeDr4SourceId(raw).error, true);
      return;
    }
    if (ID_LIKE_RE.test(raw)) {
      const norm = normalizeDr4SourceId(raw);
      if (norm.error) {
        showStatus(norm.error, true);
        return;
      }
      const foundById = state.census.find((r) => r.source_id === norm.clean);
      if (foundById) {
        hideStatus();
        selectStar(foundById);
        return;
      }
      const msg = `DR4 ${norm.clean} is outside the precomputed 346-orbit P<200 d substellar slice. Click "Query ESA TAP live" or use the Shard Locator below.`;
      clearSelectedStar(norm.clean, msg);
      renderShardLocator(norm.clean);
      $("#shard-input").value = norm.clean;
      showStatus(msg, false);
      return;
    }
    const res = matchCensusAlias(state.census, raw);
    if (res.match) {
      hideStatus();
      selectStar(res.match);
    } else if (res.partials.length) {
      showStatus(`Ambiguous or partial alias "${raw}"; pass a full star name, exact alias token, or Gaia DR4 source_id (partial matches: ${res.partials.slice(0, 5).join(", ")}).`, true);
    } else {
      showStatus(`No match for "${raw}" in the 346-orbit local census. Enter a numeric Gaia DR4 source_id for live lookup or shard resolution.`, true);
    }
  });

  $("#live-tap-btn").addEventListener("click", () => queryLiveESA($("#lookup-input").value || (state.selected?.source_id || "")));
  $("#toggle-curve-btn").addEventListener("click", () => {
    state.useNominalCurve = !state.useNominalCurve;
    if (state.selected) selectStar(state.selected, false);
  });
  $("#download-receipt-btn").addEventListener("click", () => {
    if (!state.selected) return;
    const hasUnknownMembership =
      state.selected.in_ec === null ||
      state.selected.k1_strict === null ||
      state.selected.k1_gold === null ||
      state.selected.bits_49_54_55 === null;
    const payload = {
      schema: "gaia-dr4-rv-vet/receipt-v2",
      version: DATA_VERSION,
      checked_at: new Date().toISOString(),
      source: "ESA Gaia DR4 + RvsEpochParametersSingle",
      record: state.selected,
      ...(hasUnknownMembership ? { membership_status: "unknown (not queried live)" } : {}),
      cov_stress: state.covStress[state.selected.source_id] || null,
      cdn_location: locateRegion(state.selected.source_id),
      caveats: [
        "m2_lower is ESA's 16th percentile (1σ, not 3σ) per gaiadr4.nss_masses.",
        "RV-summary selection and epoch-RV checks reuse the same underlying Gaia RVS measurements (statistically dependent).",
        "Correlated covariance check uses native DR4 correlation-scaled parameter space (8D Thiele-Innes for non-circular OrbitalAlternative, 7D/5D Campbell for Orbital and circular OrbitalAlternative) within d_M <= 3.0, ω↔ω+180° twin, and r_p >= 2 R_*. Reported min Δχ² values are optimizer upper bounds on the true global minimum.",
      ],
    };
    downloadFile(`gaia-dr4-receipt-${state.selected.source_id}.json`, JSON.stringify(payload, null, 2), "application/json");
  });
  $("#copy-sql-btn").addEventListener("click", (e) => {
    if (!state.selected) return;
    const loc = locateRegion(state.selected.source_id);
    if (loc.sql) copyText(loc.sql, e.currentTarget, "Copy DuckDB SQL");
  });

  // Census filters
  document.querySelectorAll("#census-filters .chip").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("#census-filters .chip").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.censusFilter = b.dataset.filter;
      renderScatter();
    });
  });

  // Table filters & sorting
  document.querySelectorAll("[data-tfilter]").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("[data-tfilter]").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.tableFilter = b.dataset.tfilter;
      renderTable();
    });
  });
  $("#table-search").addEventListener("input", (e) => { state.tableSearch = e.target.value; renderTable(); });
  document.querySelectorAll("#flagged-table th button").forEach((b) => {
    b.addEventListener("click", () => {
      const k = b.dataset.sort;
      if (state.sortKey === k) state.sortDir *= -1;
      else { state.sortKey = k; state.sortDir = k === "source_id" || k === "sol_type" ? 1 : -1; }
      renderTable();
    });
  });
  $("#export-csv-btn").addEventListener("click", () => {
    const resp = fetch(`./data/dr4_31_flagged.csv?v=${DATA_VERSION}`)
      .then((r) => {
        if (!r.ok) throw new Error(`CSV returned HTTP ${r.status}`);
        return r.text();
      })
      .then((t) => downloadFile("gaia_dr4_31_flagged.csv", t, "text/csv"))
      .catch((err) => showStatus(`Failed to export CSV: ${err.message}`, true));
    return resp;
  });

  // Shard locator form
  $("#shard-form").addEventListener("submit", (e) => { e.preventDefault(); renderShardLocator($("#shard-input").value); });
  $("#copy-shard-sql-btn").addEventListener("click", (e) => copyText($("#shard-sql").textContent, e.currentTarget, "Copy SQL"));

  // Killed ledger & Companion cards
  $("#killed-list").replaceChildren(...state.killed.map((k) => el("div", { class: "ledger-row" }, [
    el("div", { class: "ledger-name", text: k.candidate }),
    el("div", { class: "ledger-looked", text: k.looked_like }),
    el("div", { class: "ledger-killed", text: k.killed_by }),
  ])));
  $("#companion-grid").replaceChildren(...state.companions.map((c) => el("article", { class: "companion-item" }, [
    el("span", { class: `badge ${c.tag === "REVIEW CANDIDATE" ? "badge-nominal" : "badge-ok"}`, style: "align-self:flex-start", text: c.tag }),
    el("h3", { text: c.title }),
    el("div", { class: "companion-metric", text: c.metric }),
    el("p", { text: c.summary }),
    el("div", { class: "companion-meta", text: `${c.archive} · ${c.next_step}` }),
  ])));

  // Initial render
  const hd31560 = state.census.find((x) => x.source_id === "4879850208590379904") || state.census[0];
  selectStar(hd31560);
  renderScatter();
  renderTiers();
  renderTable();
}

init();
