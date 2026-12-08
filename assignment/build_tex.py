# -*- coding: utf-8 -*-
"""Rebuild SAAS_Case_Study.tex from SAAS_Case_Study_SUBMIT.md.

Usage:  python build_tex.py
Then:   xelatex SAAS_Case_Study.tex   (twice)
"""
import re

SRC = 'SAAS_Case_Study_SUBMIT.md'
DST = 'SAAS_Case_Study.tex'

md = open(SRC, encoding='utf-8').read()

brief_i = md.find('**Argument in brief**')
brief_end = md.find('## 1. Development')
brief = md[brief_i:brief_end].replace('**Argument in brief**', '').strip()

body = md[brief_end:md.find('## References')]
refs_raw = md[md.find('## References') + len('## References'):]


def esc(s):
    s = s.replace('\\', r'\textbackslash{}')
    for a, b in [('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'), ('_', r'\_'),
                 ('{', r'\{'), ('}', r'\}'), ('~', r'\textasciitilde{}'),
                 ('^', r'\textasciicircum{}')]:
        s = s.replace(a, b)
    s = s.replace('\u2014', '---').replace('\u2013', '--')
    s = s.replace('\u00b7', r'\textperiodcentered{}')
    s = s.replace('\u00d7', r'$\times$')
    s = s.replace('\u00a7', r'\S')
    return s


def inline(s):
    s = esc(s)
    s = re.sub(r'"([^"]*)"', r"``\1''", s)
    s = re.sub(r'\*([^*]+)\*', r'\\emph{\1}', s)
    return s


out = []
for block in body.split('\n\n'):
    b = block.strip()
    if not b:
        continue
    if b.startswith('### '):
        t = re.sub(r'^\d+\.\d+\s+', '', b[4:].strip())
        out.append(r'\subsection{%s}' % inline(t))
    elif b.startswith('## '):
        raw = b[3:].strip()
        t = re.sub(r'^\d+\.\s+', '', raw)
        if re.match(r'^\d+\.', raw):
            out.append(r'\section{%s}' % inline(t))
        else:
            out.append(r'\section*{%s}' % inline(t))
    else:
        out.append(inline(b))

for i, b in enumerate(out):
    if b.startswith('Two chains can be stated in a line each.'):
        out[i] = (r'\begin{quote}\small' + '\n'
                  + b.replace('Current: ', r'\textbf{Current: }')
                     .replace(' SAAS: ', '\\\\\n\\textbf{SAAS: }')
                  + '\n' + r'\end{quote}')
    elif b.startswith('A text schematic, qualitative rather than measured:'):
        lines = [x.strip() for x in b.split('\n') if x.strip()]
        out[i] = (r'\begin{quote}\small' + '\n'
                  + '\\\\\n'.join(inline(x) for x in lines)
                  + '\n' + r'\end{quote}')
    elif b.startswith('| Party |') and '|---|' in b:
        rows = [[c.strip() for c in line.strip().strip('|').split('|')]
                for line in b.split('\n') if line.strip().startswith('|')]
        rows = [r for r in rows if not all(set(c) <= set('-: ') for c in r)]
        lines = [r'\begin{center}\small', r'\begin{tabular}{|l|l|l|l|}', r'\hline']
        lines.append(' & '.join(r'\textbf{%s}' % inline(c) for c in rows[0]) + r' \\')
        lines.append(r'\hline')
        for r in rows[1:]:
            lines.append(' & '.join(inline(c) for c in r) + r' \\')
            lines.append(r'\hline')
        lines += [r'\end{tabular}', r'\end{center}']
        out[i] = '\n'.join(lines)

items = re.findall(r'(?m)^\[(\d+)\]\s+(.+)$', refs_raw)
ref_tex = []
for num, txt in items:
    txt = txt.strip()
    urls = re.findall(r'(https?://\S+)', txt)
    for u in urls:
        txt = txt.replace(u, r'\url{%s}' % u)
    parts = re.split(r'(\\url\{[^}]*\})', txt)
    parts = [p if p.startswith(r'\url{') else inline(p) for p in parts]
    ref_tex.append(r'\item[{[%s]}] %s' % (num, ''.join(parts)))

HEADER = r"""% !TEX program = xelatex
% ---------------------------------------------------------------------------
% UCUG1800 Group Case Study - SAAS
% Compile with XeLaTeX.  On Overleaf: Menu > Compiler > XeLaTeX.
% Chinese appears only in the reference list ([24]-[32]).  If the editor
% reports a missing CJK font, replace the \setCJKmainfont line below with:
%     \setCJKmainfont{FandolSong}
% ---------------------------------------------------------------------------
\documentclass[11pt,a4paper]{article}
\usepackage{xeCJK}
\IfFontExistsTF{FandolSong-Regular}
  {\setCJKmainfont{FandolSong-Regular}}
  {\IfFontExistsTF{FandolSong}{\setCJKmainfont{FandolSong}}{\setCJKmainfont{SimSun}}}
\usepackage[margin=2.5cm]{geometry}
\usepackage{setspace}
\usepackage{enumitem}
\usepackage[hidelinks]{hyperref}
\usepackage{xurl}
\setstretch{1.15}
\setlength{\parskip}{0.55em}
\setlength{\parindent}{0pt}
\pagestyle{plain}

\begin{document}

\begin{center}
{\LARGE\bfseries SAAS: Resolving the Academic Consequence of an Absence}\\[8pt]
{\large A Case Study of a Student Absence and Academic Accommodation System}\\[12pt]
UCUG1800 Technology \& Innovation \textperiodcentered{} HKUST(GZ) \textperiodcentered{} December 2026\\[4pt]
\emph{Submitted individually, with the instructor's approval.}
\end{center}

\vspace{2pt}
\noindent\rule{\textwidth}{0.4pt}
\vspace{6pt}
\noindent{\large\bfseries Argument in brief}
\vspace{4pt}
"""

TAIL = r"""

\section*{References}
\begingroup
\small
\begin{list}{}{\setlength{\leftmargin}{2.9em}\setlength{\itemindent}{-2.9em}\setlength{\itemsep}{3pt}\setlength{\parsep}{0pt}}
""" + '\n'.join(ref_tex) + r"""
\end{list}
\endgroup

\vspace{6pt}
{\footnotesize\noindent Sources [12]--[16] and [18] are the peer comparison drawn on in Section 2.2; [17] and [19] are studies of dropout prediction used in Sections 3.7 and 5.3; [20] is a source on fairness; [21]--[23] support the adoption analysis; [24]--[26] are procurement benchmarks, not prices for this system. Course concepts draw on [1]--[5]; [8] is a published attendance-and-engagement regulation cited in Section 5.3; [11] is the author's own repository documentation and is self-reported. References [27]--[29] are the governing instruments for a deployment in mainland China; [30]--[32] are published leave procedures at comparable institutions, cited for the process they specify rather than as evidence about this campus; [33] is a postgraduate-only Leave from Study rule, cited as an analogy for duration-tiered approvals and not as evidence about undergraduate classroom absence.}

\end{document}
"""

tex = HEADER + inline(brief) + '\n' + r'\vspace{-2pt}' + '\n' + \
      r'\noindent\rule{\textwidth}{0.4pt}' + '\n\n' + \
      '\n\n'.join(out) + TAIL

open(DST, 'w', encoding='utf-8').write(tex)
print('wrote %s  refs=%d  chars=%d' % (DST, len(items), len(tex)))
