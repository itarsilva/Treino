import sys
from copy import deepcopy
import docx
from docx.oxml.ns import qn
src, dst = sys.argv[1], sys.argv[2]
doc = docx.Document(src); body = doc.element.body
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def txt(el): return "".join(x.text or "" for x in el.iter(W + "t")).strip()
def find(start):
    m = [p for p in body if p.tag == W + "p" and (txt(p) == start if start in ("Tabela 3", "Quadro 1") else txt(p).startswith(start))]
    assert len(m) == 1, (start, len(m)); return m[0]
def set_text(p, s):
    rs = [r for r in p.iter(W + "r") if r.find(W + "t") is not None]
    rs[0].find(W + "t").text = s
    for r in rs[1:]: r.getparent().remove(r)
num_model = find("Tabela 3"); title_model = num_model.getnext()
def caption(before_el, number, title):
    a = deepcopy(num_model); set_text(a, number)
    b = deepcopy(title_model); set_text(b, title)
    before_el.addprevious(a); before_el.addprevious(b)
def note_after(tbl, text):
    model = [p for p in body.iter(W + "p") if txt(p).startswith("Nota.")][0]
    n = deepcopy(model)
    rs = [r for r in n.iter(W + "r") if r.find(W + "t") is not None]
    rs[0].find(W + "t").text = "Nota."; rs[1].find(W + "t").text = " " + text
    for r in rs[2:]: r.getparent().remove(r)
    tbl.addnext(n)
# Tabela 1: número + título
t1 = find("Tabela 1 — Prevalência"); t1sub = t1.getnext()
caption(t1, "Tabela 1", txt(t1sub)); t1.getparent().remove(t1); t1sub.getparent().remove(t1sub)
# Tabela 2
t2 = find("Tabela 2 - Obras"); caption(t2, "Tabela 2", txt(t2).split(" - ", 1)[1]); t2.getparent().remove(t2)
# Quadro 1 no mesmo padrão
q1 = find("Quadro 1"); q1t = q1.getnext(); caption(q1, "Quadro 1", txt(q1t)); q1.getparent().remove(q1); q1t.getparent().remove(q1t)
# Quadros sem título
tbls = list(body.iter(W + "tbl"))
lim = [t for t in tbls if txt(t).startswith("DadoLimite")][0]
caption(lim, "Quadro 2", "Limites declarados do estudo e tratamento adotado")
note_after(lim, "Elaborado pelos autores.")
dis = [t for t in tbls if txt(t).startswith("AchadoLeitura")][0]
caption(dis, "Quadro 3", "Achados lidos pela Teoria da Dependência de Recursos e relação com a literatura")
note_after(dis, "Elaborado pelos autores.")
doc.save(dst); print("legendas ok")
