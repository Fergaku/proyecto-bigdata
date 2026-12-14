// Prueba Sentinel-1: indicador semanal de agua superficial potencial.
//
// Este indicador NO identifica directamente agua estancada en campo. Usa baja
// retrodispersión VH como proxy SAR de agua lisa/superficial, excluyendo agua
// permanente JRC. Ejecutar primero este piloto antes del histórico completo.

var PROVINCES_ASSET = 'projects/calcium-aria-419017/assets/provincias_earth_engine';
var START = '2024-01-01';
var END_EXCLUSIVE = '2024-02-01';
var SCALE_METERS = 100;
var VH_WATER_THRESHOLD_DB = -17;

var provinces = ee.FeatureCollection(PROVINCES_ASSET).select(
  ['codigo_dpa', 'provincia'], ['codigo_provincia', 'provincia']
);
var permanentWater = ee.Image('JRC/GSW1_4/GlobalSurfaceWater')
  .select('occurrence').gte(90);
var sentinel1 = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(provinces.geometry())
  .filterDate(START, END_EXCLUSIVE)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
  .select('VH');

var start = ee.Date(START);
var end = ee.Date(END_EXCLUSIVE);
// Solo semanas completas: no publicar una fracción de semana como observación comparable.
var count = end.difference(start, 'week').floor();
var weekStarts = ee.List.sequence(0, count.subtract(1)).map(function(offset) {
  return start.advance(ee.Number(offset), 'week');
});

var weekly = ee.FeatureCollection(weekStarts.map(function(value) {
  var weekStart = ee.Date(value);
  var weekEnd = weekStart.advance(1, 'week');
  var images = sentinel1.filterDate(weekStart, weekEnd);
  var imageCount = images.size();
  return ee.Algorithms.If(imageCount.gt(0), (function() {
    var vh = images.median();
    var waterFraction = vh.lt(VH_WATER_THRESHOLD_DB)
      .and(permanentWater.not())
      .rename('fraccion_agua_sar');
    return waterFraction.reduceRegions({
      collection: provinces,
      reducer: ee.Reducer.mean(),
      scale: SCALE_METERS,
      tileScale: 4
    }).map(function(feature) {
      return feature.set({
        'fecha_inicio': weekStart.format('YYYY-MM-dd'),
        'fecha_fin_exclusiva': weekEnd.format('YYYY-MM-dd'),
        'imagenes_s1': imageCount,
        'porcentaje_agua_sar': ee.Number(feature.get('mean')).multiply(100),
        'umbral_vh_db': VH_WATER_THRESHOLD_DB,
        'escala_m': SCALE_METERS,
        'fuente': 'COPERNICUS/S1_GRD + JRC/GSW1_4',
        'definicion': 'proxy SAR: VH menor a umbral, excluyendo agua permanente'
      }).select([
        'codigo_provincia', 'provincia', 'fecha_inicio', 'fecha_fin_exclusiva',
        'imagenes_s1', 'porcentaje_agua_sar', 'umbral_vh_db', 'escala_m',
        'fuente', 'definicion'
      ]);
    });
  })(), ee.FeatureCollection([]));
})).flatten();

// No imprimir `weekly`: lanzar exclusivamente la tarea en Tasks.
var weeklyForExport = weekly.map(function(feature) {
  return feature.setGeometry(null);
});
Export.table.toDrive({
  collection: weeklyForExport,
  description: 'sentinel1_agua_superficial_piloto_2024_01',
  folder: 'proyecto-bigdata',
  fileNamePrefix: 'sentinel1_agua_superficial_piloto_2024_01',
  fileFormat: 'CSV'
});
