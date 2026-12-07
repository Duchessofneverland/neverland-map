
/* V11.2 — Map interaction and Squarespace integration */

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
        ? { center: [5, 25], zoom: 0 }
        : { center: [25, 38], zoom: 0.8 };

      super({
        ...options,
        ...worldView,
        minZoom: 0,
        cooperativeGestures: touchDevice(),
        scrollZoom: touchDevice(),
        attributionControl: {
          compact: true
        }
      });

      const map = this;
      const container = map.getContainer();

      let activated = false;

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

      /* Responsive world view */

      function getWorldCamera() {

        if (!mobile()) {
          return {
            center: [25, 38],
            zoom: 0.8
          };
        }

        const bounds = new maplibregl.LngLatBounds(
          [-165, -55],
          [155, 78]
        );

        const camera = map.cameraForBounds(
          bounds,
          {
            padding: {
              top: 24,
              bottom: 12,
              left: 8,
              right: 8
            },
            maxZoom: 1
          }
        );

        if (camera) {
          return {
            center: camera.center,
            zoom: camera.zoom
          };
        }

        return {
          center: [0, 25],
          zoom: 0
        };
      }

      /* Keep attribution accessible but collapsed */

      function collapseAttribution() {

        const attribution = container.querySelector(
          '.maplibregl-ctrl-attrib'
        );

        if (!attribution) return;

        attribution.classList.add(
          'maplibregl-compact'
        );

        if (attribution.tagName === 'DETAILS') {
          attribution.open = false;
        }

        attribution.classList.remove(
          'maplibregl-compact-show'
        );

        const button = attribution.querySelector(
          '.maplibregl-ctrl-attrib-button'
        );

        if (button && button.tagName !== 'SUMMARY') {
          button.setAttribute(
            'aria-expanded',
            'false'
          );
        }
      }

      /* Keep the globe and World buttons working */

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

      let userInteracted = false;

      container.addEventListener('pointerdown', () => {
        userInteracted = true;
      });

      map.on('movestart', event => {
        if (event.originalEvent) {
          userInteracted = true;
        }
      });

      map.once('load', () => {

        if (!userInteracted) {
          map.resize();
          map.jumpTo(getWorldCamera());
        }

        collapseAttribution();
      });

      map.once('idle', () => {
        if (!userInteracted) {
          collapseAttribution();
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
