
/* V11 — Map interaction and Squarespace integration */

(function () {
  'use strict';

  const embedded = window.parent !== window;

  const mobile = () =>
    window.matchMedia('(max-width: 600px)').matches;

  const touchDevice = () =>
    window.matchMedia('(pointer: coarse)').matches;

  if (embedded) {
    document.documentElement.classList.add('dn-embedded');
  }

  const allowedParents = [
    'https://www.duchessofneverland.com',
    'https://duchessofneverland.com'
  ];

  function sendToParent(data) {
    if (!embedded) return;

    allowedParents.forEach(origin => {
      window.parent.postMessage(data, origin);
    });
  }

  /* Automatic iframe height */

  function setupHeightReporting() {
    const root = document.getElementById('dn-explore');

    if (!root || !embedded) return;

    let previousHeight = 0;
    let scheduled = false;

    function reportHeight() {
      if (scheduled) return;

      scheduled = true;

      requestAnimationFrame(() => {
        scheduled = false;

        if (document.fullscreenElement) return;

        const height = Math.ceil(
          root.getBoundingClientRect().height
        );

        if (height > 0 && height !== previousHeight) {
          previousHeight = height;

          sendToParent({
            type: 'dn-map-height',
            height: height
          });
        }
      });
    }

    if (window.ResizeObserver) {
      new ResizeObserver(reportHeight).observe(root);
    }

    window.addEventListener('load', reportHeight);
    window.addEventListener('resize', reportHeight);

    document.addEventListener(
      'fullscreenchange',
      reportHeight
    );

    window.addEventListener('message', event => {
      if (!allowedParents.includes(event.origin)) return;
      if (event.source !== window.parent) return;

      if (event.data?.type === 'dn-map-request-height') {
        previousHeight = 0;
        reportHeight();
      }
    });

    document.fonts?.ready.then(reportHeight);

    reportHeight();
  }

  /* Integrate with the existing MapLibre map */

  const OriginalMap = maplibregl.Map;

  class NeverlandMap extends OriginalMap {

    constructor(options) {

      const worldView = mobile()
        ? { center: [58, 28], zoom: 0.8 }
        : { center: [25, 30], zoom: 1.2 };

      super({
        ...options,
        ...worldView,
        cooperativeGestures: touchDevice(),
        scrollZoom: touchDevice(),
        attributionControl: {
          compact: true
        }
      });

      const map = this;
      const container = map.getContainer();

      let activated = false;
      let worldBounds = null;

      const hint = document.createElement('div');

      hint.className = 'dn-interaction-hint';
      hint.textContent = 'Click to explore the map';
      hint.hidden = true;

      container.appendChild(hint);

      /* Desktop click-to-activate */

      function activate() {
        if (touchDevice()) return;

        activated = true;
        map.scrollZoom.enable();
        hint.hidden = true;
      }

      function deactivate() {
        if (touchDevice()) return;

        activated = false;
        map.scrollZoom.disable();
        hint.hidden = true;
      }

      container.addEventListener('pointerenter', () => {
        if (!touchDevice() && !activated) {
          hint.hidden = false;
        }
      });

      container.addEventListener('pointerleave', () => {
        hint.hidden = true;
        deactivate();
      });

      container.addEventListener('click', activate);

      document.addEventListener('pointerdown', event => {
        if (!container.contains(event.target)) {
          deactivate();
        }
      });

      window.addEventListener('blur', deactivate);

      document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
          deactivate();
        }
      });

      /* Fit the mobile world view to existing destinations */

      async function prepareWorldBounds() {
        try {
          const response = await fetch(
            './locations.json',
            { cache: 'no-cache' }
          );

          if (!response.ok) return;

          const hotels = await response.json();

          const coordinates = hotels
            .map(hotel => hotel.coordinates)
            .filter(point =>
              Array.isArray(point) &&
              point.length === 2 &&
              point.every(Number.isFinite)
            );

          if (!coordinates.length) return;

          worldBounds = new maplibregl.LngLatBounds();

          coordinates.forEach(point => {
            worldBounds.extend(point);
          });

        } catch (error) {
          console.warn(
            'Using default world framing:',
            error
          );
        }
      }

      function getWorldCamera() {
        if (!mobile()) {
          return {
            center: [25, 30],
            zoom: 1.2
          };
        }

        if (worldBounds) {
          const camera = map.cameraForBounds(
            worldBounds,
            {
              padding: {
                top: 85,
                bottom: 40,
                left: 40,
                right: 45
              },
              maxZoom: 1.8
            }
          );

          if (camera) {
            return {
              center: camera.center,
              zoom: camera.zoom
            };
          }
        }

        return {
          center: [58, 28],
          zoom: 0.8
        };
      }

      /* Keep the existing globe and World buttons working */

      const originalFlyTo = map.flyTo.bind(map);

      map.flyTo = function (camera, eventData) {

        const isWorldReset =
          Array.isArray(camera?.center) &&
          camera.center[0] === 0 &&
          camera.center[1] === 20 &&
          camera.zoom === 1.2;

        if (isWorldReset) {
          return originalFlyTo({
            ...camera,
            ...getWorldCamera()
          }, eventData);
        }

        return originalFlyTo(camera, eventData);
      };

      const boundsReady = prepareWorldBounds();

      let userInteracted = false;

      container.addEventListener('pointerdown', () => {
        userInteracted = true;
      });

      map.on('movestart', event => {
        if (event.originalEvent) {
          userInteracted = true;
        }
      });

      map.once('load', async () => {
        await boundsReady;

        if (!userInteracted) {
          map.resize();
          map.jumpTo(getWorldCamera());
        }
      });

      /* Preserve fullscreen map interaction */

      document.addEventListener(
        'fullscreenchange',
        () => {
          requestAnimationFrame(() => {
            map.resize();

            if (document.fullscreenElement) {
              activate();
            } else {
              deactivate();
            }
          });
        }
      );
    }
  }

  maplibregl.Map = NeverlandMap;

  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      setupHeightReporting
    );
  } else {
    setupHeightReporting();
  }

})();
