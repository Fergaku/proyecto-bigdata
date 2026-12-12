"""Tabla integrada provincia x semana epidemiológica para el modelado.

Une, por (codigo_provincia, anio_epi, semana_epi):
  - dengue: casos 2020 a 2025-SE20 (dengue_historico_v2.csv) convertidos a tasa con población INEC,
    y tasa publicada por el MSP desde 2025-SE21 (dengue_tasas.csv);
  - leptospirosis (leptospirosis_historico.csv);
  - lluvia CHIRPS, temperatura/humedad Open-Meteo ERA5 y agua superficial Sentinel-1 v2.

Reglas:
  - Ningún faltante se reemplaza por 0. Cada valor semanal lleva su método de origen.
  - Una diferencia multisemana (k semanas) cubre las semanas w-k+1..w; no se reparte entre ellas.
  - Variables (features) de la fila t: solo semanas <= t (rezagos).
  - Objetivo de la fila t: suma de la tasa de dengue en t+2..t+4, definida solo si esas tres
    semanas quedan cubiertas exactamente por observaciones cuyo intervalo cae dentro de la ventana.
  - Partición temporal: 'entrenamiento' si la ventana objetivo termina en 2024 o antes;
    'prueba' si la semana t es de 2025-2026; 'frontera' (se descarta) si t es de 2024 y su
    objetivo cae en 2025.

Salida: data/processed/modelado/provincia_semana.csv y manifiesto_provincia_semana.json
"""
from __future__ import annotations

import glob
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data"
SALIDA = DATOS / "processed" / "modelado"
HORIZONTE = (2, 4)  # semanas t+2 .. t+4
SEMANAS_VALIDAS = {"diferencia_acumulados", "acumulado_SE1", "diferencia_multisemana"}
LLAVE = ["codigo_provincia", "anio_epi", "semana_epi"]


def leer(ruta: Path | str) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype={"codigo_provincia": str})


def base() -> pd.DataFrame:
    cal = leer(DATOS / "processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
    cal = cal.sort_values(["anio_epi", "semana_epi"]).reset_index(drop=True)
    cal["orden"] = np.arange(len(cal))  # índice global de semana: permite ventanas que cruzan de año
    prov = leer(DATOS / "processed/dimensions/dim_provincia_inec_dpa_2020.csv")[["codigo_provincia", "provincia"]]
    b = prov.merge(cal[["anio_epi", "semana_epi", "fecha_inicio", "fecha_fin", "orden"]], how="cross")
    pob = leer(DATOS / "processed/facts/fact_poblacion_provincia_anual_inec_epp_revision_2024.csv")
    pob = pob.rename(columns={"anio": "anio_epi", "poblacion": "poblacion_inec"})[["codigo_provincia", "anio_epi", "poblacion_inec"]]
    return b.merge(pob, on=["codigo_provincia", "anio_epi"], how="left")


def dengue(b: pd.DataFrame) -> pd.DataFrame:
    casos = leer(DATOS / "extracted/dengue_historico_v2.csv").rename(columns={"anio": "anio_epi", "semana": "semana_epi"})
    casos = casos[~((casos.anio_epi == 2025) & (casos.semana_epi >= 21))]
    casos = casos.merge(b[LLAVE + ["poblacion_inec"]], on=LLAVE, how="left")
    casos["dengue_tasa_100k"] = casos.casos / casos.poblacion_inec * 1e5
    casos["dengue_fuente_tasa"] = "casos MSP / poblacion INEC"
    casos = casos.rename(columns={"casos": "dengue_casos", "metodo": "dengue_metodo", "semanas_cubiertas": "dengue_semanas_cubiertas"})
    tasas = leer(DATOS / "extracted/dengue_tasas.csv").rename(columns={
        "anio": "anio_epi", "semana": "semana_epi", "tasa_semana_100k": "dengue_tasa_100k",
        "metodo": "dengue_metodo", "semanas_cubiertas": "dengue_semanas_cubiertas"})
    tasas["dengue_casos"] = np.nan  # desde 2025-SE21 el MSP no publica casos por provincia
    tasas["dengue_fuente_tasa"] = "tasa publicada MSP"
    cols = LLAVE + ["dengue_casos", "dengue_tasa_100k", "dengue_metodo", "dengue_semanas_cubiertas", "dengue_fuente_tasa"]
    d = pd.concat([casos[cols], tasas[cols]], ignore_index=True)
    assert not d.duplicated(LLAVE).any(), "semanas de dengue duplicadas"
    return d


def leptospirosis() -> pd.DataFrame:
    l = leer(DATOS / "extracted/leptospirosis_historico.csv").rename(columns={"anio": "anio_epi", "semana": "semana_epi"})
    l = l.rename(columns={"casos": "lepto_casos", "metodo": "lepto_metodo", "semanas_cubiertas": "lepto_semanas_cubiertas",
                          "era_definicion": "lepto_definicion"})
    l = l[LLAVE + ["lepto_casos", "lepto_metodo", "lepto_semanas_cubiertas", "lepto_definicion"]]
    assert not l.duplicated(LLAVE).any(), "semanas de leptospirosis duplicadas"
    return l


def clima() -> pd.DataFrame:
    c = leer(DATOS / "processed/climate/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv")
    c = c[LLAVE + ["lluvia_acumulada_mm"]].rename(columns={"lluvia_acumulada_mm": "lluvia_mm"})
    o = leer(DATOS / "processed/climate/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv")
    o = o[LLAVE + ["temperatura_media_c", "humedad_relativa_media_pct"]]
    return c.merge(o, on=LLAVE, how="outer")


def sentinel(b: pd.DataFrame) -> pd.DataFrame:
    archivos = sorted(glob.glob(str(DATOS / "raw/sentinel1/sentinel1_cambio_v2_inec_*_se*.csv")))
    s = pd.concat((leer(f) for f in archivos), ignore_index=True)
    s = s.merge(b[["codigo_provincia", "fecha_inicio", "anio_epi", "semana_epi"]].drop_duplicates(),
                on=["codigo_provincia", "fecha_inicio"], how="inner")
    s = s.rename(columns={"porcentaje_agua_nueva": "s1_agua_nueva_pct", "estado_observacion": "s1_estado"})
    s.loc[s.s1_estado != "observada", "s1_agua_nueva_pct"] = np.nan
    assert not s.duplicated(LLAVE).any(), "semanas de Sentinel-1 duplicadas"
    return s[LLAVE + ["s1_agua_nueva_pct", "s1_estado"]], len(archivos)


def suma_ventana(t: pd.DataFrame, valor: str, cubiertas: str, metodo: str) -> pd.Series:
    """Suma de `valor` en t+2..t+4 por provincia; NaN si la ventana no queda cubierta exactamente."""
    salida = pd.Series(np.nan, index=t.index)
    for _, g in t.groupby("codigo_provincia"):
        obs = g[g[metodo].isin(SEMANAS_VALIDAS) & g[valor].notna()]
        fin = obs.orden.to_numpy()
        ini = fin - obs[cubiertas].fillna(1).astype(int).to_numpy() + 1
        val = obs[valor].to_numpy()
        for idx, o in zip(g.index, g.orden.to_numpy()):
            a, z = o + HORIZONTE[0], o + HORIZONTE[1]
            dentro = (ini >= a) & (fin <= z)
            if dentro.any() and (fin[dentro] - ini[dentro] + 1).sum() == z - a + 1:
                salida[idx] = val[dentro].sum()
    return salida


def rezagos(t: pd.DataFrame, columna: str, n: int, prefijo: str | None = None) -> None:
    g = t.groupby("codigo_provincia")[columna]
    for k in range(1, n + 1):
        t[f"{prefijo or columna}_lag{k}"] = g.shift(k)


def main() -> None:
    b = base()
    s1, n_s1 = sentinel(b)
    t = (b.merge(dengue(b), on=LLAVE, how="left").merge(leptospirosis(), on=LLAVE, how="left")
          .merge(clima(), on=LLAVE, how="left").merge(s1, on=LLAVE, how="left"))
    t = t.sort_values(["codigo_provincia", "orden"]).reset_index(drop=True)
    t["s1_estado"] = t.s1_estado.fillna("sin_dato")

    # Valor semanal utilizable como variable: solo semanas de una sola semana (no multisemana).
    t["dengue_tasa_semana"] = t.dengue_tasa_100k.where(t.dengue_semanas_cubiertas.fillna(0) == 1)
    t["lepto_casos_semana"] = t.lepto_casos.where(t.lepto_semanas_cubiertas.fillna(0) == 1)
    rezagos(t, "dengue_tasa_semana", 4, "dengue_tasa")
    rezagos(t, "lepto_casos_semana", 4, "lepto_casos")
    rezagos(t, "lluvia_mm", 4, "lluvia")
    rezagos(t, "temperatura_media_c", 2, "temperatura")
    rezagos(t, "humedad_relativa_media_pct", 2, "humedad")
    rezagos(t, "s1_agua_nueva_pct", 2, "s1_agua")
    g = t.groupby("codigo_provincia")
    t["lluvia_4sem_mm"] = g.lluvia_mm.transform(lambda x: x.rolling(4, min_periods=4).sum())

    t["objetivo_dengue_tasa_t2_t4"] = suma_ventana(t, "dengue_tasa_100k", "dengue_semanas_cubiertas", "dengue_metodo")
    lep = suma_ventana(t, "lepto_casos", "lepto_semanas_cubiertas", "lepto_metodo")
    t["objetivo_lepto_casos_t2_t4"] = lep
    t["objetivo_lepto_hay_casos_t2_t4"] = (lep > 0).astype("Int64").where(lep.notna())

    # Alerta (clasificación): objetivo por encima del percentil 75 de la propia provincia,
    # calculado SOLO con filas de 2020-2023 para no usar información del periodo de prueba.
    ref = t[t.anio_epi <= 2023].groupby("codigo_provincia").objetivo_dengue_tasa_t2_t4.quantile(0.75)
    t["umbral_alerta_dengue_p75"] = t.codigo_provincia.map(ref)
    obj = t.objetivo_dengue_tasa_t2_t4
    t["objetivo_dengue_alerta"] = (obj > t.umbral_alerta_dengue_p75).astype("Int64").where(obj.notna())

    ultimo_2024 = t.loc[t.anio_epi == 2024, "orden"].max()
    t["particion"] = np.where(t.anio_epi >= 2025, "prueba",
                     np.where(t.orden + HORIZONTE[1] <= ultimo_2024, "entrenamiento", "frontera"))
    t = t.drop(columns=["orden"])
    SALIDA.mkdir(parents=True, exist_ok=True)
    t.to_csv(SALIDA / "provincia_semana.csv", index=False)

    resumen = {
        "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "filas": len(t), "provincias": int(t.codigo_provincia.nunique()),
        "archivos_sentinel1": n_s1,
        "filas_por_particion": t.particion.value_counts().to_dict(),
        "filas_con_objetivo_dengue": t.groupby("particion").objetivo_dengue_tasa_t2_t4.apply(lambda x: int(x.notna().sum())).to_dict(),
        "alertas_dengue_por_particion": t.groupby("particion").objetivo_dengue_alerta.apply(lambda x: int(x.fillna(0).sum())).to_dict(),
        "filas_con_objetivo_lepto": t.groupby("particion").objetivo_lepto_hay_casos_t2_t4.apply(lambda x: int(x.notna().sum())).to_dict(),
        "cobertura_variables_pct": {c: round(100 * t[c].notna().mean(), 1) for c in
                                    ["dengue_tasa_semana", "lepto_casos_semana", "lluvia_mm", "temperatura_media_c", "s1_agua_nueva_pct"]},
        "reglas": __doc__.split("Reglas:")[1].split("Salida:")[0].strip(),
    }
    (SALIDA / "manifiesto_provincia_semana.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in resumen.items() if k != "reglas"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
