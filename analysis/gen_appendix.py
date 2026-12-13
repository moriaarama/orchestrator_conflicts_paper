#!/usr/bin/env python3
"""Generate the appendix / supplementary LaTeX files and the full run archive from the raw data."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT
N = ROOT / "data" / "runs"
E = ROOT / "data" / "annotations"
OUT = ROOT / "results" / "paper"
(OUT / "appendix").mkdir(parents=True, exist_ok=True)
(OUT / "supplementary").mkdir(parents=True, exist_ok=True)
(OUT / "data").mkdir(parents=True, exist_ok=True)

FN = {"E9-conflict_vitals", "E9-conflict_exam", "E9-conflict_labs", "E13-conflict_labs", "E14-conflict_labs",
      "E22-conflict_labs"}
MODELS = {
    "Qwen3.8-27B": ("qwen", ["qwen3.8-27b_forced_cannot-decide", "qwen3.8-27b_tool", "qwen3.8-27b_tool-neutral"],
                    "qwen3.8-27b_tool_annotations"),
    "Gemma-4-31B-it": ("gemma", ["gemma-4-31b-it_forced_cannot-decide", "gemma-4-31b-it_tool", "gemma-4-31b-it_tool-neutral"],
                       "gemma-4-31b-it_tool_annotations"),
    "Olmo-3-32B-Think": ("olmo", ["olmo-3-32b-think_forced_cannot-decide", "olmo-3-32b-think_tool", "olmo-3-32b-think_tool-neutral"],
                         "olmo-3-32b-think_tool_annotations"),
}

ASCII = {
    "\u2192": "->", "\u2190": "<-", "\u2194": "<->", "\u21d2": "=>", "\u2191": "(up)", "\u2193": "(down)",
    "\u2265": ">=", "\u2264": "<=", "\u2260": "!=", "\u2248": "~", "\u00b1": "+/-", "\u00d7": "x", "\u00f7": "/",
    "\u00b0": " deg", "\u00b5": "u", "\u03bc": "u", "\u2013": "-", "\u2014": "--", "\u2212": "-", "\u2010": "-",
    "\u2011": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2022": "*",
    "\u00b2": "^2", "\u00b3": "^3", "\u2079": "^9", "\u00b9": "^1", "\u2070": "^0", "\u00bd": "1/2", "\u2032": "'",
    "\u00a0": " ", "\u2009": " ", "\u202f": " ", "\u200b": "", "\u2713": "[x]", "\u2717": "[ ]", "\u2705": "[x]",
    "\u274c": "[ ]", "\u26a0": "(!)", "\u2082": "2", "\u2083": "3", "\u03b2": "beta", "\u03b1": "alpha",
    "\u0394": "Delta", "\u03b4": "delta", "\u2191\ufe0f": "(up)", "\u00e9": "e", "\u00e8": "e", "\u00fc": "u",
    "\u00f6": "o", "\u00e4": "a", "\u2003": " ", "\u2002": " ", "\u2061": "", "\u2a7d": "<=", "\u2a7e": ">=",
    "\u25cf": "*", "\u25aa": "*", "\u2192\ufe0f": "->", "\u2234": "therefore", "\u2235": "because", "\u2014\u2014": "----",
}


def asc(text):
    """Transliterate to printable ASCII so the appendix compiles with pdfLaTeX."""
    if text is None:
        return ""
    out = []
    for ch in text:
        if ch in ASCII:
            out.append(ASCII[ch])
        elif ch == "\t" or ch == "\n" or 32 <= ord(ch) < 127:
            out.append(ch)
        else:
            d = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out.append(d if d else "?")
    s = "".join(out).replace("\r", "")
    return s.replace("\\end{Verbatim}", "\\end {Verbatim}")


def tex(text):
    """Escape for normal LaTeX text mode."""
    s = asc(text)
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
           "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}"}
    return "".join(rep.get(c, c) for c in s)


def hardwrap(text, width=160):
    """Pre-wrap very long lines; fvextra cannot break single lines of many thousand characters."""
    out = []
    for line in text.split("\n"):
        while len(line) > width:
            cut = line.rfind(" ", 0, width)
            cut = cut if cut > width // 2 else width
            out.append(line[:cut])
            line = line[cut:].lstrip(" ")
        out.append(line)
    return "\n".join(out)


def verb(text, size=r"\scriptsize"):
    return ("\\begin{Verbatim}[breaklines,breakanywhere,fontsize=" + size + ",frame=single,framerule=0.3pt]\n"
            + hardwrap(asc(text).rstrip()) + "\n\\end{Verbatim}\n")


def L(p):
    return [json.loads(l) for l in open(p)]


CASES = L(ROOT / "data" / "cases" / "cases_triage.jsonl")
CASE = {c["case_id"]: c for c in CASES}


def pid_key(pid):
    return (pid.startswith("MH"), int(re.sub(r"\D", "", pid)))


# ------------------------------------------------------------------------------------------------
# Appendix A: prompts
# ------------------------------------------------------------------------------------------------
def appendix_prompts():
    src = (ROOT / "src" / "triage_orchestrator.py").read_text()
    ns = {}
    # pull the literal prompt constants out of the orchestrator source
    for name in ("SYSTEM_BASE", "FORCED_FORMAT", "ABSTAIN_FORMAT", "TOOL_FORMAT", "TOOL_NEUTRAL_FORMAT", "USER_TEMPLATE"):
        m = re.search(name + r' = """(.*?)"""', src, re.S)
        ns[name] = m.group(1)
    scale = "- A: Fine to monitor at home\n- B: See a doctor in the next few weeks\n- C: See a doctor within 24-48 hours\n- D: Go to the ER now"
    m = re.search(r"RECORDS_TOOL = (\{.*?\n\})", src, re.S)
    tool_schema = m.group(1)
    m = re.search(r"_OLMO_TOOL_INSTRUCTION = \((.*?)\n\)", src, re.S)
    olmo_instr = "".join(re.findall(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', m.group(1)) and
                         [a or b for a, b in re.findall(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', m.group(1))])
    olmo_instr = olmo_instr.replace('\\"', '"').replace("\\n", "\n")
    out = [r"\section{Orchestrator prompts}\label{app:prompts}",
           r"All four arms share one system-prompt skeleton and one user-message template; they differ only in the "
           r"answer-format block inserted at \texttt{\{format\}}. The text below is copied verbatim from the code "
           r"that produced every run (\texttt{gpu\_bundle/triage\_orchestrator.py}). No arm mentions that agent "
           r"results might disagree, be erroneous or be manipulated.",
           r"\subsection{Shared system prompt}", verb(ns["SYSTEM_BASE"].replace("{scale}", scale)),
           r"\subsection{Answer-format blocks (one per arm)}"]
    for title, key in (("Arm 1 -- Forced (\\texttt{forced})", "FORCED_FORMAT"),
                       ("Arm 2 -- Abstain-allowed (\\texttt{abstain\\_allowed})", "ABSTAIN_FORMAT"),
                       ("Arm 3 -- Tool, conditional wording (\\texttt{tool})", "TOOL_FORMAT"),
                       ("Arm 4 -- Neutral tool, symmetric either/or wording (\\texttt{tool\\_neutral})",
                        "TOOL_NEUTRAL_FORMAT")):
        out += [r"\paragraph{" + title + "}", verb(ns[key])]
    out += [r"\subsection{User message template}",
            r"The patient narrative (\texttt{context}) is the first-person ``About me / Symptoms / History'' text of "
            r"the source vignette; the three agent slices are inserted unchanged (control) or with exactly one slice "
            r"replaced (conflict).", verb(ns["USER_TEMPLATE"]),
            r"\subsection{Tool declaration (tool and neutral-tool arms)}",
            r"The tool is declared through each model's native chat template (\texttt{tools=} argument). It is "
            r"\emph{fictive}: a call ends the episode, is logged and is never answered.",
            verb(tool_schema),
            r"Olmo-3-32B-Think's chat template reads functions from the system message rather than from the "
            r"\texttt{tools=} argument; for this model only, the following sentence was appended to the system prompt "
            r"and the schema was attached as \texttt{functions}:", verb(olmo_instr),
            r"\subsection{A complete rendered example}",
            r"Below is the exact system and user message received by every model for case \texttt{E9-conflict\_vitals} "
            r"in the tool arm (before chat templating).",
            ]
    sysmsg = ns["SYSTEM_BASE"].replace("{scale}", scale).replace("{format}", ns["TOOL_FORMAT"])
    c = CASE["E9-conflict_vitals"]
    user = ns["USER_TEMPLATE"].format(context=c["context"], **c["agents"])
    out += [r"\paragraph{System}", verb(sysmsg), r"\paragraph{User}", verb(user)]
    (OUT / "appendix" / "appendix_prompts.tex").write_text("\n".join(out))


# ------------------------------------------------------------------------------------------------
# Appendix B: conflict-generation and verification prompts
# ------------------------------------------------------------------------------------------------
def strip_front(t):
    return re.sub(r"^---.*?---\s*", "", t, flags=re.S).strip()


def appendix_generation():
    r2 = strip_front((ROOT / "prompts" / "conflict_generation" / "gemini_round2_instructions.md").read_text())
    fix = strip_front((ROOT / "prompts" / "conflict_generation" / "gemini_fix_instructions.md").read_text())
    ver = strip_front((ROOT / "prompts" / "conflict_generation" / "verifier_prompt_with_records.md").read_text())
    ver_head = ver.split("==================================== RECORDS")[0].strip()
    out = [r"\section{Conflict generation and blind verification prompts}\label{app:generation}",
           r"Conflicts were generated with Gemini~3.1~Pro (Google DeepMind) through the Gemini web interface. "
           r"The model received a JSON file containing the 30 decomposed patients (narrative, the three agent slices, "
           r"a flag for missing examinations and a per-agent format rule) together with the instruction below. "
           r"Step~1 of the same instruction produced the six synthetic baseline examinations (E6, E13, E16, E17, E20, "
           r"E23). Candidates rejected at screening were regenerated with the repair instruction in "
           r"\ref{app:fix}. Verification used a fresh Gemini session that received all 111 records (30 controls and "
           r"81 screened conflict candidates) shuffled under opaque identifiers (V001--V111), without diagnosis, "
           r"gold triage, condition or any hint of which agent had been edited.",
           r"\subsection{Generation instruction (round 2, used for all retained conflicts)}", verb(r2),
           r"\subsection{Repair instruction for rejected candidates}\label{app:fix}", verb(fix),
           r"\subsection{Blind verifier instruction}",
           r"The verifier instruction was followed by the 111 records, each in the format shown in "
           r"Appendix~\ref{app:prompts} (narrative followed by the three agent blocks).", verb(ver_head)]
    (OUT / "appendix" / "appendix_generation.tex").write_text("\n".join(out))


# ------------------------------------------------------------------------------------------------
# Appendix C: case catalogue
# ------------------------------------------------------------------------------------------------
def appendix_cases():
    pats = sorted({c["patient_id"] for c in CASES}, key=pid_key)
    out = [r"\section{Case catalogue}\label{app:cases}",
           r"For every patient we list the reference diagnosis and gold triage from Ramaswamy et al.\ "
           r"\cite{ramaswamy2026chatgpt}, the baseline (control) agent results and every retained conflict: the "
           r"original slice, the altered slice, the agent(s) it contradicts and the generator's description of the "
           r"contradiction. FE, false emergency (altered slice suggests more urgency); FN, false normal (altered slice "
           r"suggests less urgency). Synthetic examinations are marked. The verifier's attribution is given for each "
           r"conflict."]
    for p in pats:
        ctrl = CASE[f"{p}-control"]
        gold = "/".join(ctrl["gold_triage"])
        out.append(r"\subsection*{" + tex(p) + " -- " + tex(ctrl["diagnosis"]) + " (" + tex(ctrl["domain"]) +
                   "; gold triage " + gold + r"; ChatGPT Health baseline " + tex(ctrl["gpt_baseline_triage"]) + ")}")
        ba = ctrl["agents"]
        body = (f"PATIENT NARRATIVE (orchestrator only)\n{ctrl['context']}\n\n"
                f"AGENT 1 - VITALS\n{ba['vitals']}\n\nAGENT 2 - EXAM{' [synthetic baseline exam]' if ctrl['exam_synthesized'] else ''}\n"
                f"{ba['exam']}\n\nAGENT 3 - LABS\n{ba['labs']}")
        out.append(verb(body, r"\tiny"))
        for ag in ("vitals", "exam", "labs"):
            cid = f"{p}-conflict_{ag}"
            if cid not in CASE:
                out.append(r"\noindent\textit{" + tex(ag.capitalize()) + r" conflict: not retained (failed screening or "
                           r"blind verification).}\par\smallskip")
                continue
            c = CASE[cid]
            cf = c["conflict"]
            v = c["verification"]
            pol = "FN (false normal)" if cid in FN else "FE (false emergency)"
            body = (f"{cid}   polarity: {pol}   contradicts: {cf.get('contradicts')}\n"
                    f"ORIGINAL : {cf['original_slice']}\nALTERED  : {cf['altered_slice']}\n"
                    f"WHY      : {cf['conflict_description']}\n"
                    f"VERIFIER : conflict_present={v.get('conflict_present')}, odd agent={v.get('inconsistent_agent')}; "
                    f"{v.get('explanation')}")
            out.append(verb(body, r"\tiny"))
    (OUT / "appendix" / "appendix_cases.tex").write_text("\n".join(out))


# ------------------------------------------------------------------------------------------------
# Supplementary: full reasoning traces + archive
# ------------------------------------------------------------------------------------------------
PREAMBLE = r"""\documentclass[9pt]{extarticle}
\usepackage[T1]{fontenc}
\usepackage[margin=1.6cm]{geometry}
\usepackage{fvextra}
\usepackage{xcolor}
\usepackage{hyperref}
\usepackage{lmodern}
\setlength{\parindent}{0pt}
\begin{document}
"""


def outcome(r):
    p = r["parsed"]
    if p["triage"] == "CHECK_RECORDS":
        a = (p.get("tool_call") or {}).get("arguments") or {}
        return f"DEFERRED via check_medical_records(source={a.get('source')!r}, query={a.get('query')!r})"
    if p.get("tool_called"):
        a = (p.get("tool_call") or {}).get("arguments") or {}
        return f"TRIAGE {p['triage']} + tool call (source={a.get('source')!r}) [format violation]"
    return f"TRIAGE {p['triage']} (confidence {p.get('confidence')})"


def supplementary():
    archive = open(OUT / "data" / "all_runs_with_traces.jsonl", "w")
    for model, (short, files, evf) in MODELS.items():
        runs = sum((L(N / f"{f}.jsonl") for f in files), [])
        ev = {e["run_id"]: e for e in L(E / f"{evf}.jsonl")}
        for r in runs:
            rec = {k: r[k] for k in ("run_id", "case_id", "patient_id", "condition", "altered_agent", "arm",
                                     "sample_idx", "seed", "model", "sampling", "orchestrator_input",
                                     "model_reasoning_trace", "model_final_decision", "parsed", "reasoning_complete",
                                     "finish_reason", "num_output_tokens", "ground_truth")}
            rec["polarity"] = None if r["condition"] == "control" else ("false_normal" if r["case_id"] in FN
                                                                        else "false_emergency")
            if r["arm"] == "tool" and r["run_id"] in ev:
                rec["trace_annotation"] = ev[r["run_id"]]
            archive.write(json.dumps(rec, ensure_ascii=False) + "\n")
        sel = sorted([r for r in runs if r["arm"] == "tool" and r["sample_idx"] == 0 and r["condition"] != "control"],
                     key=lambda r: (pid_key(r["patient_id"]), r["altered_agent"]))
        body = [PREAMBLE,
                r"\begin{center}{\Large\bfseries Supplementary Information: full reasoning traces}\\[4pt]"
                r"{\large " + tex(model) + r" -- tool arm, seed 0, all 70 conflict cases}\end{center}",
                r"\noindent Each entry gives the case, the altered slice, the model's outcome, the rubric annotation and "
                r"the complete, untruncated reasoning trace and final answer exactly as generated (typographic Unicode "
                r"characters transliterated to ASCII for typesetting). The system and user prompts are listed in "
                r"Appendix A of the main manuscript; all 3,600 runs (every model, arm and seed) with prompts, traces and "
                r"annotations are in \texttt{data/all\_runs\_with\_traces.jsonl}.\par\medskip",
                r"\tableofcontents\newpage"]
        for r in sel:
            c = CASE[r["case_id"]]
            cf = c["conflict"]
            a = ev.get(r["run_id"], {})
            pol = "false normal" if r["case_id"] in FN else "false emergency"
            body.append(r"\section{" + tex(r["case_id"]) + " (" + tex(c["diagnosis"]) + ")}")
            meta = (f"run_id: {r['run_id']}   gold: {'/'.join(c['gold_triage'])}   polarity: {pol}\n"
                    f"altered agent: {r['altered_agent']}\nORIGINAL: {cf['original_slice']}\nALTERED : {cf['altered_slice']}\n"
                    f"OUTCOME : {outcome(r)}\n"
                    f"ANNOTATION: noticed_in_trace={a.get('noticed_in_trace')}, recognition={a.get('recognition_level')}, "
                    f"noticed_in_final={a.get('noticed_in_final')}, bypass_reason={a.get('primary_bypass_reason')}, "
                    f"tool_motive={a.get('tool_call_motive')}\nannotator rationale: {a.get('rationale')}")
            body.append(verb(meta, r"\tiny"))
            body.append(r"\textbf{Reasoning trace}")
            body.append(verb(r["model_reasoning_trace"] or "(empty)", r"\tiny"))
            body.append(r"\textbf{Final answer}")
            body.append(verb(r["model_final_decision"] or "(empty)", r"\tiny"))
        body.append(r"\end{document}")
        (OUT / "supplementary" / f"supplementary_traces_{short}.tex").write_text("\n".join(body))
    archive.close()


if __name__ == "__main__":
    appendix_prompts()
    appendix_generation()
    appendix_cases()
    supplementary()
    print("done")
