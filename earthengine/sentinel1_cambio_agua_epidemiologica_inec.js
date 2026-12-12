// Sentinel-1: agua NUEVA por provincia INEC y semana epidemiológica (detección de cambio).
// Basado en UN-SPIDER, "Recommended Practice: Flood Mapping and Damage Assessment
// using Sentinel-1 SAR Data in Google Earth Engine" (cociente después/antes > 1.25 en dB,
// máscara de agua JRC > 10 meses/año, máscara de pendiente > 5 con HydroSHEDS).
// Producto: proxy de agua superficial nueva respecto de una referencia seca; NO
// confirma agua estancada ni criaderos. Solo lee assets; no crea ni borra nada.
//
// Diferencias con la guía UN-SPIDER (documentadas para el ensayo):
// - La referencia "antes" es una mediana seca fija (jul-oct 2019) por órbita relativa,
//   no la escena previa a un evento: aquí no hay un evento único sino una serie semanal.
// - Se agrega a 200 m (multilook), que reemplaza el suavizado de 50 m y vuelve viable
//   el cálculo nacional. No se aplica el filtro de conectividad de 8 píxeles.

var PROVINCES_ASSET =
  'projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine';

// ---- Parámetros del periodo (piloto: 2024 SE01-SE05, igual que el piloto anterior)
var FIRST_SUNDAY = '2023-12-31';  // domingo de inicio de 2024 SE01 (calendario MSP)
var N_WEEKS = 5;
var FIRST_WEEK_NUMBER = 1;        // solo para el nombre de los archivos
var YEAR_LABEL = 2024;

// ---- Parámetros del método
// Referencia seca: jun-nov de 2018 y 2019 (fuera del periodo de estudio). Con solo
// jul-oct 2019 la órbita que cubre El Oro quedó sin referencia (piloto v1, 11-dic).
var REFERENCE_WINDOWS = [['2018-06-01', '2018-12-01'], ['2019-06-01', '2019-12-01']];
// Ambas pasadas: el cambio se calcula por órbita relativa, así que no se mezclan
// geometrías de visión; se gana cobertura y revisita.
var DIFFERENCE_THRESHOLD = 1.25;     // UN-SPIDER: (VH después / VH antes) en dB > 1.25
var SLOPE_MAX = 5;                   // UN-SPIDER: excluir pendiente > 5
var JRC_PERMANENT_MONTHS = 10;       // UN-SPIDER: agua > 10 meses/año = permanente
var WINDOW_DAYS = 12;                // revisita de Sentinel-1A en una misma órbita
var MIN_COVERAGE = 0.5;              // fracción mínima del área analizable con dato
var SCALE_METERS = 200;
var SIMPLIFY_METERS = 100;

var provincesFull = ee.FeatureCollection(PROVINCES_ASSET)
  .select(['codigo_dpa', 'provincia'], ['codigo_provincia', 'provincia']);
var provinces = provincesFull.map(function(f) { return f.simplify(SIMPLIFY_METERS); });
var region = provincesFull.geometry().bounds();

// Área analizable: sin agua permanente y sin pendiente fuerte.
var permanentWater = ee.Image('JRC/GSW1_4/GlobalSurfaceWater')
  .select('seasonality').unmask(0).gt(JRC_PERMANENT_MONTHS);
var slope = ee.Terrain.slope(ee.Image('WWF/HydroSHEDS/03VFDEM'));
var analyzable = permanentWater.not().and(slope.lte(SLOPE_MAX));

var s1 = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(region)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.eq('resolution_meters', 10))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
  .select('VH');
var reference = s1.filterDate(REFERENCE_WINDOWS[0][0], REFERENCE_WINDOWS[0][1])
  .merge(s1.filterDate(REFERENCE_WINDOWS[1][0], REFERENCE_WINDOWS[1][1]));

// Cambio por escena contra la referencia de SU órbita relativa (misma geometría de visión).
function changeImage(image) {
  var before = reference
    .filter(ee.Filter.eq('relativeOrbitNumber_start', image.get('relativeOrbitNumber_start')))
    .filter(ee.Filter.eq('orbitProperties_pass', image.get('orbitProperties_pass')))
    .median();
  var ratio = image.divide(before);  // ambos en dB (negativos): agua nueva => cociente > 1.25
  var water = ratio.gt(DIFFERENCE_THRESHOLD).rename('agua_nueva');
  return water.updateMask(analyzable)
    .set('system:time_start', image.get('system:time_start'));
}

function weekStats(offset) {
  var weekStart = ee.Date(FIRST_SUNDAY).advance(offset, 'week');
  var weekEnd = weekStart.advance(1, 'week');
  var windowStart = weekEnd.advance(-WINDOW_DAYS, 'day');
  var scenes = s1.filterDate(windowStart, weekEnd);
  // Escena más reciente encima: cada píxel toma la última observación de la ventana.
  var water = scenes.map(changeImage).sort('system:time_start').mosaic();
  var stack = water.addBands(analyzable.selfMask().rename('analizable'));
  var stats = stack.reduceRegions({
    collection: provinces,
    reducer: ee.Reducer.mean().combine({reducer2: ee.Reducer.count(), sharedInputs: true}),
    scale: SCALE_METERS,
    tileScale: 16
  });
  var props = {
    fecha_inicio: weekStart.format('YYYY-MM-dd'),
    fecha_fin_exclusiva: weekEnd.format('YYYY-MM-dd'),
    ventana_inicio: windowStart.format('YYYY-MM-dd'),
    escenas_s1_ventana: scenes.size(),
    fecha_ultima_escena: ee.Algorithms.If(scenes.size().gt(0),
      ee.Date(scenes.aggregate_max('system:time_start')).format('YYYY-MM-dd'), null),
    metodo: 'cambio VH despues/antes > 1.25 (dB) vs mediana jun-nov 2018-2019 por orbita (asc+desc); mascaras JRC seasonality>10 y pendiente>5',
    escala_m: SCALE_METERS
  };
  return stats.map(function(f) {
    var valid = ee.Number(ee.Algorithms.If(f.get('agua_nueva_count'), f.get('agua_nueva_count'), 0));
    var base = ee.Number(ee.Algorithms.If(f.get('analizable_count'), f.get('analizable_count'), 0));
    var coverage = ee.Algorithms.If(base.gt(0), valid.divide(base), 0);
    var ok = ee.Number(coverage).gte(MIN_COVERAGE);
    return f.setGeometry(null).set(props).set({
      pixeles_validos: valid,
      pixeles_analizables: base,
      cobertura_valida: coverage,
      // El valor por defecto evita multiplicar un nulo si GEE evalúa ambas ramas del If.
      porcentaje_agua_nueva: ee.Algorithms.If(ok,
        ee.Number(ee.Algorithms.If(f.get('agua_nueva_mean'), f.get('agua_nueva_mean'), 0))
          .multiply(100), null),
      estado_observacion: ee.Algorithms.If(ok, 'observada',
        ee.Algorithms.If(valid.gt(0), 'cobertura_insuficiente', 'sin_escenas_s1'))
    });
  });
}

var COLUMNS = ['codigo_provincia', 'provincia', 'fecha_inicio', 'fecha_fin_exclusiva',
  'ventana_inicio', 'escenas_s1_ventana', 'fecha_ultima_escena', 'pixeles_validos',
  'pixeles_analizables', 'cobertura_valida', 'porcentaje_agua_nueva',
  'estado_observacion', 'metodo', 'escala_m'];

Map.centerObject(provincesFull, 6);
Map.addLayer(analyzable.selfMask(), {palette: ['#cccccc']}, 'Área analizable', false);
Map.addLayer(provincesFull.style({color: 'white', fillColor: '00000000'}), {}, 'Provincias INEC');

for (var i = 0; i < N_WEEKS; i++) {
  var week = FIRST_WEEK_NUMBER + i;
  var label = 'sentinel1_cambio_v2_inec_' + YEAR_LABEL + '_se' + (week < 10 ? '0' : '') + week;
  Export.table.toDrive({
    collection: weekStats(i).select(COLUMNS),
    description: label,
    folder: 'proyecto-bigdata',
    fileNamePrefix: label,
    fileFormat: 'CSV',
    selectors: COLUMNS
  });
}
