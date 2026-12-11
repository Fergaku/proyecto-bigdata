// CHIRPS v2 diario por provincia INEC y semana epidemiológica ecuatoriana.
// Antes de ejecutar: cargar el GeoJSON INEC validado como un Table asset NUEVO
// y sustituir solo este identificador. No modificar el asset geoBoundaries heredado.
var PROVINCES_ASSET = 'projects/REEMPLAZAR/assets/inec_dpa_2020_provincias';
var START = '2019-12-29'; // Inicio de 2020-SE01: domingo.
var END_EXCLUSIVE = '2027-01-03'; // Fin de 2026-SE53: domingo siguiente.
var SCALE_METERS = 5566;

var provinces = ee.FeatureCollection(PROVINCES_ASSET)
  .select(['codigo_dpa', 'provincia'], ['codigo_provincia', 'provincia']);
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').select('precipitation');
var start = ee.Date(START);
var end = ee.Date(END_EXCLUSIVE);
var weeks = ee.List.sequence(0, end.difference(start, 'week').subtract(1));

function labels(weekStart) {
  // El lunes equivalente preserva la numeración usada por el calendario MSP.
  var monday = ee.Date(weekStart).advance(1, 'day');
  return {
    anio_epi: ee.Number.parse(monday.format('YYYY')),
    semana_epi: ee.Number.parse(monday.format('ww'))
  };
}

var coverage = ee.FeatureCollection(weeks.map(function(offset) {
  var weekStart = start.advance(ee.Number(offset), 'week');
  var weekEnd = weekStart.advance(1, 'week');
  var key = labels(weekStart);
  var days = chirps.filterDate(weekStart, weekEnd).size();
  return ee.Feature(null, {
    anio_epi: key.anio_epi, semana_epi: key.semana_epi,
    fecha_inicio: weekStart.format('YYYY-MM-dd'),
    fecha_fin_exclusiva: weekEnd.format('YYYY-MM-dd'),
    dias_chirps_disponibles: days,
    estado: ee.Algorithms.If(days.eq(7), 'completa', 'incompleta_o_ausente'),
    fuente: 'UCSB-CHG/CHIRPS/DAILY'
  });
}));

var weeklyCollections = weeks.map(function(offset) {
  var weekStart = start.advance(ee.Number(offset), 'week');
  var weekEnd = weekStart.advance(1, 'week');
  var key = labels(weekStart);
  var daily = chirps.filterDate(weekStart, weekEnd);
  var days = daily.size();
  // Evita reduceRegions sobre una imagen sin bandas cuando no hay siete días.
  return ee.Algorithms.If(days.eq(7),
    ee.FeatureCollection(daily.sum().reduceRegions({
      collection: provinces, reducer: ee.Reducer.mean(), scale: SCALE_METERS, tileScale: 4
    }).filter(ee.Filter.notNull(['mean'])).map(function(feature) {
      return feature.set({
        anio_epi: key.anio_epi, semana_epi: key.semana_epi,
        fecha_inicio: weekStart.format('YYYY-MM-dd'),
        fecha_fin_exclusiva: weekEnd.format('YYYY-MM-dd'),
        dias_chirps_disponibles: days, lluvia_acumulada_mm: feature.get('mean'),
        fuente: 'UCSB-CHG/CHIRPS/DAILY',
        estadistico_espacial: 'media de píxeles CHIRPS en polígono provincial INEC',
        escala_m: SCALE_METERS
      }).select(['codigo_provincia', 'provincia', 'anio_epi', 'semana_epi',
        'fecha_inicio', 'fecha_fin_exclusiva', 'dias_chirps_disponibles',
        'lluvia_acumulada_mm', 'fuente', 'estadistico_espacial', 'escala_m']);
    }), ee.FeatureCollection([]));
});

var weekly = ee.FeatureCollection(weeklyCollections).flatten().map(function(feature) {
  return feature.setGeometry(null);
});

Export.table.toDrive({collection: weekly, description: 'chirps_inec_se_epi_2020_2026',
  folder: 'proyecto-bigdata', fileNamePrefix: 'chirps_inec_se_epi_2020_2026', fileFormat: 'CSV'});
Export.table.toDrive({collection: coverage, description: 'chirps_inec_cobertura_epi_2020_2026',
  folder: 'proyecto-bigdata', fileNamePrefix: 'chirps_inec_cobertura_epi_2020_2026', fileFormat: 'CSV'});
