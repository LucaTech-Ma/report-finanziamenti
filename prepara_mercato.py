"""Prepara i dati della pagina «Mercato» del Report Finanziamenti dai report Federauto.

Legge i file dell'osservatorio (2-aree/04-moov/osservatorio-mercato/dati/marchi.json e mercato.json,
scritti da estrai_federauto.py) e tiene solo i marchi del concessionario e le vendite senza noleggio:
privati più società. Un documento per report Federauto, con il mese (parziale, fino al giorno del report)
e il periodo da inizio anno, ciascuno con l'anno prima.

Scrive in dati-locali/ (esclusa da git, i numeri non entrano mai nel repository):
    mercato.json      i documenti, per la prova sull'artefatto
    04_mercato.sql    da incollare in Supabase > SQL Editor, dopo sql/04_mercato_schema.sql

Uso, dalla cartella report-finanziamenti-supabase:
    python prepara_mercato.py
"""
import json
from pathlib import Path

QUI = Path(__file__).resolve().parent
DATI = QUI.parents[1] / "04-moov" / "osservatorio-mercato" / "dati"
USCITA = QUI / "dati-locali"

# chiave del marchio nel report finanziamenti -> nome nei report Federauto
MARCHI = {"opel": "Opel", "peugeot": "Peugeot", "citroen": "Citroën", "suzuki": "Suzuki", "mazda": "Mazda", "leapmotor": "Leapmotor"}
CANALI = ("Privati", "Società")  # vendite senza noleggio

marchi = json.loads((DATI / "marchi.json").read_text(encoding="utf-8"))
mercato = json.loads((DATI / "mercato.json").read_text(encoding="utf-8"))

docs = {}
def doc(agg):
    return docs.setdefault(agg, {"aggiornamento": agg, "periodi": {}, "mercato": {}, "marchi": {}})

def somma(dove, ambito, r):
    v = dove.setdefault(ambito, [0, 0])
    v[0] += int(r["auto"]); v[1] += int(r["auto_anno_prima"])

for r in mercato:
    if r["dimensione"] == "Canale" and r["voce"] in CANALI:
        d = doc(r["aggiornamento"]); somma(d["mercato"], r["ambito"], r); d["periodi"][r["ambito"]] = r["periodo"]

nomi = {v: k for k, v in MARCHI.items()}
for r in marchi:
    if r["marca"] in nomi and r["canale"] in CANALI:
        d = doc(r["aggiornamento"]); somma(d["marchi"].setdefault(nomi[r["marca"]], {}), r["ambito"], r)

# controlli: ogni report ha mese e anno per il mercato
for agg, d in docs.items():
    assert set(d["mercato"]) == {"mese", "anno"}, (agg, d["mercato"].keys())
    mancano = [k for k in MARCHI if k not in d["marchi"]]
    if mancano: print(f"{agg}: marchi assenti nel report: {', '.join(mancano)}")

USCITA.mkdir(exist_ok=True)
elenco = [docs[k] for k in sorted(docs)]
(USCITA / "mercato.json").write_text(json.dumps(elenco, ensure_ascii=False, indent=1), encoding="utf-8")
righe = ",\n".join(f"  ('{d['aggiornamento']}', '{json.dumps(d, ensure_ascii=False).replace(chr(39), chr(39) * 2)}'::jsonb)" for d in elenco)
sql = f"""-- Dati Federauto per la pagina «Mercato»: vendite a privati e società dei marchi del concessionario.
-- Generato da prepara_mercato.py. Da incollare in Supabase > SQL Editor > New query, poi "Run".
-- Si può rilanciare: aggiorna i report già presenti.
insert into public.mercato (aggiornamento, dati) values
{righe}
on conflict (aggiornamento) do update set dati = excluded.dati;
"""
(USCITA / "04_mercato.sql").write_text(sql, encoding="utf-8")
print(f"{len(elenco)} report: {', '.join(docs)} -> dati-locali/mercato.json e 04_mercato.sql")
