# Calibrazione dalla mappa ufficiale BeMobi

I tratti a pagamento dell'app (`ZONES` in `index.html`) sono ricavati dalla mappa
"Mappa delle Zone di Sosta" su https://www.bemobi.it/strisce-blu (21/12/2026).

1. Screenshot della mappa ufficiale a zoom 16 che coprono tutta l'area (viewport 1400 px).
2. `reg.py`: allinea ogni screenshot alla rete stradale OSM (`tools/osm-roads.json`) con cross-correlazione.
3. `extract.py`: estrae i pixel arancio (Zona A), verdi (Zona B) e viola (abbonamento) e li converte in lat/lon.
4. `snap.py`: aggancia i pixel ai tratti di strada OSM e ricava gli intervalli colorati.
5. `gen.py`: nomi leggibili, stalli dell'abbonamento dall'elenco ufficiale, tratti senza strada OSM ricostruiti dai pixel → `zones.json`.
6. `check.py`: controllo incrociato (copertura dei pixel ufficiali e conferma dei tratti generati).

Ultimo controllo: Zona A 100% / 100%, Zona B 100% coperta / 90% confermata, abbonamento 97% coperto.
