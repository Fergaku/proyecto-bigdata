// Piloto Sentinel-1 por provincia INEC y semana epidemiológica ecuatoriana.
// Producto: proxy de agua superficial potencial; NO confirma agua estancada.
// Lee únicamente el asset INEC ya cargado: no crea, modifica ni elimina assets.

var PROVINCES_ASSET =
  'projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine';
// Cinco semanas epidemiológicas completas: domingo a domingo (fin exclusivo).
var START = '2023-12-31';
var END_EXCLUSIVE = '2024-02-04';
// 500 m es deliberado para el piloto nacional: reduce memoria en Earth Engine.
// La resolución nativa Sentinel-1 sigue siendo 10 m; esta es sólo la escala de
// agregación provincial. No comparar este piloto con una futura serie a otra escala.
var SCALE_METERS = 500;
var ORBIT_PASS = 'DESCENDING';
var VH_WATER_THRESHOLD_DB = -17; // Experimental; no es clasificación validada.

// Geometrías simplificadas a 100 m: el polígono INEC completo (costa, islas y
// Galápagos con miles de vértices) es lo que más memoria consume en reduceRegions.
// 100 m es 5 veces menor que la escala de agregación (500 m), así que el cambio
// en el área de cada provincia es despreciable para un porcentaje provincial.
var SIMPLIFY_METERS = 100;
var provincesFull = ee.FeatureCollection(PROVINCES_ASSET)
  .select(['codigo_dpa', 'provincia'], ['codigo_provincia', 'provincia']);
var provinces = provincesFull.map(function(feature) {
  return feature.simplify(SIMPLIFY_METERS);
});

// `unmask(0)` evita que áreas sin agua histórica en JRC desaparezcan del
// denominador. JRC v1.4 sólo describe 1984–2021: es una máscara estática.
var permanentWater = ee.Image('JRC/GSW1_4/GlobalSurfaceWater')
  .select('occurrence').unmask(0).gte(90);

// Una única configuración homogénea. No mezclar ascendente/descendente ni
// resoluciones en un mismo indicador semanal.
var sentinel1 = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(provincesFull.geometry().bounds())
  .filterDate(START, END_EXCLUSIVE)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.eq('resolution_meters', 10))
  .filter(ee.Filter.eq('orbitProperties_pass', ORBIT_PASS))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
  .select('VH');

var start = ee.Date(START);
var end = ee.Date(END_EXCLUSIVE);
// Número de semanas calculado en el cliente: se exporta UNA tarea por semana.
// Una sola tarea con todas las semanas agotó la memoria (error code 8).
var N_WEEKS = 5;
function baseProperties(weekStart, weekEnd, imageCount) {
  return {
    fecha_inicio: weekStart.format('YYYY-MM-dd'),
    fecha_fin_exclusiva: weekEnd.format('YYYY-MM-dd'),
    imagenes_s1: imageCount,
    fuente: 'COPERNICUS/S1_GRD',
    mascara_agua_permanente: 'JRC/GSW1_4/GlobalSurfaceWater occurrence >= 90 (1984-2021)',
    configuracion_sar: 'IW; VH; 10 m; ' + ORBIT_PASS,
    umbral_vh_db: VH_WATER_THRESHOLD_DB,
    escala_m: SCALE_METERS,
    definicion: 'proxy experimental: VH < umbral, excluyendo agua permanente histórica JRC'
  };
}

function noObservation(province, properties) {
  return province.set(properties).set({
    estado_observacion: 'sin_escenas_s1',
    pixeles_validos: null,
    porcentaje_agua_superficial_potencial: null
  });
}

function weekStats(offset) {
  var weekStart = start.advance(ee.Number(offset), 'week');
  var weekEnd = weekStart.advance(1, 'week');
  var images = sentinel1.filterDate(weekStart, weekEnd);
  var imageCount = images.size();
  var properties = baseProperties(weekStart, weekEnd, imageCount);

  return ee.Algorithms.If(imageCount.gt(0), (function() {
    var vh = images.median();
    // El denominador es la cobertura válida Sentinel-1 fuera de agua permanente.
    var validMask = vh.mask().and(permanentWater.not());
    var potentialWater = vh.lt(VH_WATER_THRESHOLD_DB)
      .updateMask(validMask)
      .rename('porcentaje_agua_superficial_potencial');
    // Una sola reducción por semana. La versión anterior hacía dos reduceRegions
    // y un cruce por provincia, que agotó la memoria de Earth Engine.
    var provinceStats = potentialWater.reduceRegions({
      collection: provinces,
      reducer: ee.Reducer.mean().combine({
        reducer2: ee.Reducer.count(), sharedInputs: true
      }),
      scale: SCALE_METERS,
      tileScale: 16
    });
    return provinceStats.map(function(feature) {
      var valid = feature.get('count');
      var hasValidPixels = ee.Algorithms.If(
        ee.Algorithms.IsEqual(valid, null), false, ee.Number(valid).gt(0));
      return feature.set(properties).set({
        pixeles_validos: valid,
        porcentaje_agua_superficial_potencial: ee.Algorithms.If(
          hasValidPixels, ee.Number(feature.get('mean')).multiply(100), null),
        estado_observacion: ee.Algorithms.If(
          hasValidPixels, 'observada', 'sin_pixeles_validos')
      });
    });
  })(), provinces.map(function(province) {
    return noObservation(province, properties);
  }));
}

var COLUMNS = [
  'codigo_provincia', 'provincia', 'fecha_inicio', 'fecha_fin_exclusiva',
  'imagenes_s1', 'pixeles_validos', 'porcentaje_agua_superficial_potencial',
  'estado_observacion', 'umbral_vh_db', 'escala_m', 'configuracion_sar',
  'mascara_agua_permanente', 'fuente', 'definicion'
];

Map.centerObject(provincesFull, 6);
Map.addLayer(provincesFull, {color: 'white'}, 'Provincias INEC DPA 2020');

// Un CSV por semana con indicador y cobertura juntos (antes eran dos tareas que
// repetían todo el cálculo). Las semanas sin escenas quedan como nulos explícitos.
for (var i = 0; i < N_WEEKS; i++) {
  var label = 'sentinel1_inec_epi_piloto_2024_se' + (i < 9 ? '0' : '') + (i + 1);
  var table = ee.FeatureCollection(weekStats(i))
    .map(function(feature) { return feature.setGeometry(null); })
    .select(COLUMNS);
  Export.table.toDrive({
    collection: table,
    description: label,
    folder: 'proyecto-bigdata',
    fileNamePrefix: label,
    fileFormat: 'CSV'
  });
}
