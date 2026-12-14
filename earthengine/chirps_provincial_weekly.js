// CHIRPS v2 diario agregado por provincia y semana ISO.
// Sube data/processed/provincias.geojson como Table asset de Earth Engine y
// sustituye PROVINCES_ASSET antes de ejecutar este archivo en Code Editor.
var PROVINCES_ASSET = 'projects/calcium-aria-419017/assets/provincias_earth_engine';
var START = '2020-01-06'; // lunes de ISO 2020-SE02
// CHIRPS v2 final disponible hasta septiembre de 2026 al preparar este lote.
// El corte es el lunes posterior a la última semana íntegra disponible (SE39).
var END_EXCLUSIVE = '2026-09-28';
var SCALE_METERS = 5566;

var provinces = ee.FeatureCollection(PROVINCES_ASSET).select(
  ['codigo_dpa', 'provincia'], ['codigo_provincia', 'provincia']
);
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').select('precipitation');
var start = ee.Date(START);
var end = ee.Date(END_EXCLUSIVE);
var count = end.difference(start, 'week').toInt();
var weekStarts = ee.List.sequence(0, count.subtract(1)).map(function(offset) {
  return start.advance(ee.Number(offset), 'week');
});

var weekly = ee.FeatureCollection(weekStarts.map(function(value) {
  var weekStart = ee.Date(value);
  var weekEnd = weekStart.advance(1, 'week');
  var accumulated = chirps.filterDate(weekStart, weekEnd).sum();
  return accumulated.reduceRegions({
    collection: provinces,
    reducer: ee.Reducer.mean(),
    scale: SCALE_METERS,
    tileScale: 4
  }).map(function(feature) {
    return feature.set({
      'anio': ee.Number.parse(weekStart.format('YYYY')),
      'semana': ee.Number.parse(weekStart.format('ww')),
      'fecha_inicio': weekStart.format('YYYY-MM-dd'),
      'fecha_fin_exclusiva': weekEnd.format('YYYY-MM-dd'),
      'lluvia_acumulada_mm': feature.get('mean'),
      'fuente': 'UCSB-CHG/CHIRPS/DAILY',
      'estadistico_espacial': 'media de píxeles CHIRPS en polígono provincial',
      'escala_m': SCALE_METERS
    }).select([
      'codigo_provincia', 'provincia', 'anio', 'semana', 'fecha_inicio',
      'fecha_fin_exclusiva', 'lluvia_acumulada_mm', 'fuente',
      'estadistico_espacial', 'escala_m'
    ]);
  });
})).flatten();

// No imprimir `weekly` en Console: fuerza una evaluación interactiva costosa.
// La colección se calcula en segundo plano únicamente al ejecutar la tarea.
// Eliminar geometrías antes de exportar: se conservan como asset y no deben
// repetirse en cada fila provincia × semana del CSV.
var weeklyForExport = weekly.map(function(feature) {
  return feature.setGeometry(null);
});
Export.table.toDrive({
  collection: weeklyForExport,
  description: 'chirps_provincial_semanal_2020_2026_tabla',
  folder: 'proyecto-bigdata',
  fileNamePrefix: 'chirps_provincial_semanal_2020_2026_tabla',
  fileFormat: 'CSV'
});
