"""Minimal markdown to ACL LaTeX converter for paper_draft_v1.md (page-count check)."""
import re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
GREEK = {"θ": r"\theta", "μ": r"\mu", "λ": r"\lambda", "ρ": r"\rho", "Σ": r"\Sigma", "ε": r"\epsilon"}


def esc(t):
    t = t.replace("\\", r"\textbackslash{}")
    for c in "&%#_":
        t = t.replace(c, "\\" + c)
    t = t.replace("~", r"\textasciitilde{}")
    return t


def inline(t):
    # protect code spans
    codes = []
    def code(m):
        codes.append(m.group(1)); return f"\x00C{len(codes)-1}\x00"
    t = re.sub(r"`([^`]*)`", code, t)
    cites = []
    def cite(m):
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        cites.append("\\citep{" + ",".join(keys) + "}"); return f"\x00K{len(cites)-1}\x00"
    t = re.sub(r"\[(@[^\]]+)\]", cite, t)
    # math-ish tokens
    maths = []
    def mk(m):
        maths.append(m.group(0)); return f"\x00M{len(maths)-1}\x00"
    t = re.sub(r"R\(q\) = [^\n]*", lambda m: mk(m), t) if t.startswith("R(q)") else t
    t = re.sub(r"\bÂ_[a-z]\b|\b[A-Za-z]_[a-z]\b|\bR_[a-z]+\b", mk, t)
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"(?<![\w*])\*(.+?)\*(?![\w*])", r"\\emph{\1}", t)
    t = t.replace("−", "--").replace("≤", r"$\leq$").replace("≥", r"$\geq$").replace("×", r"$\times$").replace("→", r"$\rightarrow$")
    t = t.replace("Â", r"$\hat A$")
    for g, l in GREEK.items():
        t = t.replace(g, f"${l}$")
    t = t.replace("’", "'").replace("“", "``").replace("”", "''").replace("é", r"\'e")
    def unmath(m):
        s = maths[int(m.group(1))]
        s = s.replace("Â", r"\hat A")
        a, b = s.split("_", 1)
        return f"${a}_{{{b}}}$"
    t = re.sub(r"\x00M(\d+)\x00", unmath, t)
    t = re.sub(r"\x00K(\d+)\x00", lambda m: cites[int(m.group(1))], t)
    t = re.sub(r"\x00C(\d+)\x00", lambda m: r"\texttt{" + esc(codes[int(m.group(1))]) + "}", t)
    t = t.replace("%", "%")
    return t


def table(rows, caption):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"^\|[-| ]+\|$", r.strip())]
    n = len(cells[0])
    out = ["\\begin{table*}[t]\\centering\\footnotesize" if n > 4 else "\\begin{table}[t]\\centering\\footnotesize",
           r"\resizebox{" + (r"\textwidth" if n > 4 else r"\columnwidth") + r"}{!}{\begin{tabular}{" + "l" * n + r"}\toprule"]
    out.append(" & ".join(inline(c) for c in cells[0]) + r" \\ \midrule")
    for r in cells[1:]:
        out.append(" & ".join(inline(c) for c in r) + r" \\")
    out.append(r"\bottomrule\end{tabular}}")
    out.append("\\caption{" + inline(caption) + "}")
    out.append("\\end{table*}" if n > 4 else "\\end{table}")
    return "\n".join(out)


def convert(md):
    lines = md.split("\n")
    out, i, title = [], 0, ""
    para = []
    def flush():
        if para:
            out.append(inline(" ".join(para)) + "\n"); para.clear()
    while i < len(lines):
        L = lines[i]
        if L.startswith("# "):
            title = L[2:]; i += 1; continue
        if L.startswith("(Draft 1") or L.startswith("(Citation keys"):
            i += 1; continue
        m = re.match(r"^(#{2,4}) (.*)", L)
        if m:
            flush()
            lvl = len(m.group(1)); name = m.group(2)
            if name == "Abstract":
                j = i + 1
                while not lines[j].strip(): j += 1
                out.append("\\begin{abstract}\n" + inline(lines[j]) + "\n\\end{abstract}\n")
                i = j + 1; continue
            if name == "Appendix":
                break
            name = re.sub(r"^\d+(\.\d+)* ", "", name)
            out.append("\\" + {2: "section", 3: "subsection", 4: "subsubsection"}[lvl] + "{" + inline(name) + "}")
            i += 1; continue
        if L.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            while i < len(lines) and not lines[i].strip(): i += 1
            cap = lines[i]; i += 1
            cap = re.sub(r"^Table [\w]+\. ", "", cap)
            out.append(table(rows, cap)); continue
        m = re.match(r"^!\[(.*)\]\((.*)\)", L)
        if m:
            flush()
            cap = re.sub(r"^Figure 1\. ", "", m.group(1))
            out.append("\\begin{figure*}[t]\\centering\\includegraphics[width=0.9\\textwidth]{" + m.group(2).replace(".png", ".pdf") + "}\\caption{" + inline(cap) + "}\\end{figure*}")
            i += 1; continue
        if re.match(r"^\d+\. ", L):
            flush()
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i])); i += 1
            out.append("\\begin{enumerate}\\itemsep0pt\n" + "\n".join("\\item " + inline(x) for x in items) + "\n\\end{enumerate}")
            continue
        if L.startswith("R(q) = "):
            flush()
            out.append("\\[R(q) = c_q + \\sum_{\\theta}\\sum_{y} b(\\theta) K_q(y \\mid \\theta) L(\\mu_q(y), \\theta)\\]"); i += 1; continue
        if not L.strip():
            flush()
        else:
            para.append(L)
        i += 1
    flush()
    return title, "\n".join(out)


title, body = convert((root / "paper_draft_v1.md").read_text(encoding="utf-8"))
tex = r"""\documentclass[11pt]{article}
\usepackage[review]{acl}
\usepackage{times,latexsym,amsmath,amssymb,booktabs,graphicx}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\graphicspath{{../}}
\title{%s}
\author{Anonymous ACL submission}
\begin{document}
\maketitle
%s
\bibliography{refs_v1}
\bibliographystyle{acl_natbib}
\end{document}
""" % (inline(title), body)
(root / "build" / "main.tex").write_text(tex, encoding="utf-8")
print("ok")
