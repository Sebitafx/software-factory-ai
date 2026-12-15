import {it,expect} from "vitest";
import {low,totals} from "./stats";
it("marca el umbral como alerta y suma unidades",()=>{
  expect(low({stock:3,minimum:3})).toBe(true);
  expect(low({stock:4,minimum:3})).toBe(false);
  expect(totals([])).toEqual([0,0,0]);
  expect(totals([{id:1,name:"Libro",category:"Lectura",stock:1,minimum:2}])).toEqual([1,1,1]);
});
