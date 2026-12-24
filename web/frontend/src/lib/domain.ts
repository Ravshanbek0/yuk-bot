// Names for the API shapes the interface works with. The shapes themselves are generated from
// the OpenAPI schema (`npm run types`), so a backend change that breaks the UI fails the build.

import type { components } from "./api/schema";

type Schemas = components["schemas"];

export type Load = Schemas["Load"];
export type LocationRef = Schemas["LocationRef"];
export type MapPlace = Schemas["MapPlace"];
export type MapRoute = Schemas["MapRoute"];
export type CargoType = Schemas["CargoTypeEnum"];
export type TruckType = Schemas["TruckTypeEnum"];
export type LoadStatus = Schemas["LoadStatusEnum"];

// `Record<..., true>` makes the compiler complain when the API adds a value that the interface
// has no label for.
const cargoTypeSet: Record<CargoType, true> = {
  cement: true,
  building_materials: true,
  grain_flour: true,
  fruit_vegetables: true,
  food: true,
  textiles: true,
  cotton: true,
  furniture: true,
  appliances: true,
  household: true,
  metal: true,
  chemicals: true,
  fertilizer: true,
  fuel: true,
  vehicles_parts: true,
  machinery: true,
  packaging: true,
  other: true,
};
export const cargoTypes = Object.keys(cargoTypeSet) as CargoType[];

const truckTypeSet: Record<TruckType, true> = {
  fura: true,
  refrigerator: true,
  isuzu: true,
  gazel: true,
  flatbed: true,
  tanker: true,
  container: true,
  dump: true,
  van: true,
};
export const truckTypes = Object.keys(truckTypeSet) as TruckType[];
