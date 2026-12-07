// NAUTILUS-V6 | ENCABEZADO ACADEMICO
// Institucion: Tecnologico Nacional de Mexico, Campus Leon
// Materia: Sistemas Programables
// Periodo: Agosto - Diciembre 2026
// Proyecto: NAUTILUS-V6
// Equipo: 11
// Integrantes:
//   Gonzalez Valderrama Carla Navil
//   Torres Juarez Fabian
//   Campos Govea Johan Yohed
// Archivo: interfaz/Servidor/tests/telemetry-cards.test.js

import test from 'node:test';
import assert from 'node:assert/strict';
import { Telemetry } from '../telemetry.js';

function fixture() {
  let now=10000;
  const model=new Telemetry('test',()=>now);
  return { model, accept:(topic,data)=>model.accept(model.prefix+'telemetry/'+topic,Buffer.from(JSON.stringify({schema:1,...data}))),
    reading:()=>model.snapshot(true).lectura, advance:ms=>{now+=ms;} };
}
const position={valid:true,fix:true,latitude_deg:21,longitude_deg:-101};

test('transmite velocidad y curso GPS sin calcularlos desde PWM',()=>{
  const f=fixture();f.accept('gps',{...position,speed_knots:2.5,course_deg:84.4});
  assert.equal(f.reading().velocidadKn,2.5);assert.equal(f.reading().rumboDeg,84.4);
});
test('cero es una velocidad medida y un curso ausente no se inventa',()=>{
  const f=fixture();f.accept('gps',{...position,speed_knots:0,course_deg:null});
  assert.equal(f.reading().velocidadKn,0);assert.equal(f.reading().rumboDeg,null);
});
test('GPS anterior sin RMC conserva posición y deja movimiento sin lectura',()=>{
  const f=fixture();f.accept('gps',position);
  assert.equal(f.reading().gpsFix,true);assert.equal(f.reading().velocidadKn,null);assert.equal(f.reading().rumboDeg,null);
});
test('la velocidad caduca antes que la última posición',()=>{
  const f=fixture();f.accept('gps',{...position,speed_knots:2.5,course_deg:84.4});f.advance(3000);
  assert.equal(f.reading().gpsFix,true);assert.equal(f.reading().velocidadKn,null);assert.equal(f.reading().rumboDeg,null);
  f.advance(7000);assert.equal(f.reading().gpsFix,false);
});
test('sin fix no se muestra velocidad ni curso aunque el paquete incluya valores',()=>{
  const f=fixture();f.accept('gps',{...position,speed_knots:2.5,course_deg:84.4});
  f.accept('gps',{valid:false,fix:false,speed_knots:null,course_deg:null});
  assert.equal(f.reading().velocidadKn,null);assert.equal(f.reading().rumboDeg,null);
});
test('rechaza velocidad o curso fuera de contrato',()=>{
  const f=fixture();
  assert.equal(f.accept('gps',{...position,speed_knots:-1}),false);
  assert.equal(f.accept('gps',{...position,course_deg:360}),false);
  assert.equal(f.accept('gps',{...position,course_deg:'84'}),false);
});
test('el sensor óptico entrega cm y voltios sin convertirlos a un porcentaje ficticio',()=>{
  const f=fixture();f.accept('optical/tank',{valid:true,distance_cm:9.575,voltage_v:1.14,fill_percent:null});
  assert.equal(f.reading().distanciaTanqueCm,9.575);assert.equal(f.reading().voltajeNivelV,1.14);assert.equal(f.reading().nivelTanquePct,null);
});
test('conserva porcentaje calibrado y limpia muestras inválidas o caducadas',()=>{
  const f=fixture();f.accept('optical/tank',{valid:true,distance_cm:9,voltage_v:1.2,fill_percent:40});
  assert.equal(f.reading().nivelTanquePct,40);
  f.accept('optical/tank',{valid:false,distance_cm:null,voltage_v:null,fill_percent:null});
  assert.equal(f.reading().distanciaTanqueCm,null);assert.equal(f.reading().nivelTanquePct,null);
  f.accept('optical/tank',{valid:true,distance_cm:9,voltage_v:1.2,fill_percent:40});f.advance(10000);
  assert.equal(f.reading().distanciaTanqueCm,null);assert.equal(f.reading().nivelTanquePct,null);
});
