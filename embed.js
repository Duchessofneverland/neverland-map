
/* V11.3 — Responsive world framing and Squarespace integration */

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

  /* Desktop map proportions */

  const style = document.createElement('style');

  style.textContent = `
    @media (min-width: 601px) {
      #dn-map,
      .dn-embedded #dn-map,
      .dn-embedded #dn-explore.dn-collapsed #dn-map {
        height: clamp(450px, 52vw, 850px);
      }
    }
  `;

  document.head.appendChild(style);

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

  /* MapLibre integration */

  const OriginalMap = maplibregl.Map;

  class NeverlandMap extends OriginalMap {

    constructor(options) {

      const worldView = mobile()
        ? { center: [30, 25], zoom: 0 }
        : { center: [10, 25], zoom: 0 };

      super({
        ...options,
        ...worldView,
        minZoom: 0,
        renderWorldCopies: false,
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

        const bounds = mobile()
          ? new maplibregl.LngLatBounds(
              [-105, -55],
              [165, 78]
            )
          : new maplibregl.LngLatBounds(
              [-175, -58],
              [175, 83]
            );

        const camera = map.cameraForBounds(
          bounds,
          {
            padding: {
              top: 16,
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

        return mobile()
          ? {
              center: [30, 25],
              zoom: 0
            }
          : {
              center: [10, 25],
              zoom: 0
            };
      }

      /* Compact attribution */

      let attributionObserver = null;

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

      function setupAttribution() {

        collapseAttribution();

        const attribution = container.querySelector(
          '.maplibregl-ctrl-attrib'
        );

        if (!attribution) return;

        let manuallyOpened = false;

        attribution.addEventListener('click', () => {
          manuallyOpened = true;
          attributionObserver?.disconnect();
        }, true);

        attributionObserver = new MutationObserver(() => {

          if (manuallyOpened) return;

          if (
            attribution.classList.contains(
              'maplibregl-compact-show'
            ) ||
            attribution.open === true
          ) {
            collapseAttribution();
          }
        });

        attributionObserver.observe(attribution, {
          attributes: true,
          attributeFilter: ['class', 'open']
        });
      }

      /* Globe and World reset buttons */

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

        setupAttribution();
      });

      /* Preserve fullscreen interaction */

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
