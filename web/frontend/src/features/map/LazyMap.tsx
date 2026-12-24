import { Suspense, lazy } from "react";

import { Icon } from "../../ui/Icon";
import type { MapViewProps } from "./MapView";

// MapLibre is about 800 KB. It is fetched when a page that shows a map is opened, so the
// landing page, /design text and the list never wait for it.
const MapView = lazy(() => import("./MapView"));

export function LazyMap(props: MapViewProps) {
  return (
    <Suspense
      fallback={
        <div
          className={props.className ? `map ${props.className}` : "map"}
          data-theme={props.theme}
          aria-busy="true"
        >
          <div className="map__loading" aria-hidden="true">
            <Icon name="spinner" size={24} className="ui-spinner" />
          </div>
        </div>
      }
    >
      <MapView {...props} />
    </Suspense>
  );
}
