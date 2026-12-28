/* Duchess of Neverland – Website Navigation */

(function () {
  "use strict";

  const script = document.currentScript;
  if (!script || !script.src) return;

  const base = new URL(".", script.src);
  const scope = script.dataset.scope;
  const path = location.pathname.replace(/\/+$/, "");

  // Allows us to test on the homepage before going site-wide.
  if (scope === "home" && path !== "" && path !== "/home") return;

  if (window.donNavigationLoaded) return;
  window.donNavigationLoaded = true;

  function ready() {
    return new Promise(function (resolve) {
      if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", resolve, { once: true });
      } else {
        resolve();
      }
    });
  }

  function loadStyles() {
    return new Promise(function (resolve, reject) {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = new URL("navigation.css", base).href;
      link.onload = resolve;
      link.onerror = reject;
      document.head.appendChild(link);
    });
  }

  function validUrl(url) {
    return typeof url === "string" &&
      url.startsWith("/") &&
      !url.startsWith("//") &&
      !url.includes("\\");
  }

  function depth(items) {
    return Math.max(
      1,
      ...items.map(item =>
        item.children ? 1 + depth(item.children) : 1
      )
    );
  }

  function validateItems(items) {
    if (!Array.isArray(items) || !items.length) return false;

    return items.every(item =>
      typeof item.name === "string" &&
      (item.children
        ? validateItems(item.children)
        : validUrl(item.url))
    );
  }

  /* Desktop navigation */

  function buildDesktop(trigger, items, index) {
    const folder = trigger.parentElement.querySelector(
      ".header-nav-folder-content"
    );

    if (!folder || folder.classList.contains("don-nav-folder")) return;

    const count = depth(items);
    const menu = document.createElement("div");
    menu.className = "don-nav-grid";

    const columns = [];
    const active = [];

    for (let i = 0; i < count; i++) {
      const column = document.createElement("div");
      column.className = "don-nav-column";
      column.id = "don-nav-column-" + index + "-" + i;
      menu.appendChild(column);
      columns.push(column);
    }

    function select(level, item, button) {
      if (active[level] === button) return;

      if (active[level]) {
        active[level].setAttribute("aria-expanded", "false");
      }

      active[level] = button;
      button.setAttribute("aria-expanded", "true");
      render(level + 1, item.children);
    }

    function render(level, entries) {
      if (level >= count) return;

      for (let i = level; i < count; i++) {
        columns[i].replaceChildren();
        active[i] = null;
      }

      entries.forEach(function (item) {
        const element = document.createElement(
          item.children ? "button" : "a"
        );

        element.className = "don-nav-item";
        element.textContent = item.name;

        if (item.children) {
          element.type = "button";
          element.setAttribute("aria-expanded", "false");
          element.setAttribute(
            "aria-controls", columns[level + 1].id
          );

          element.addEventListener("click", function () {
            select(level, item, element);
          });

          element.addEventListener("pointerenter", function (event) {
            if (event.pointerType === "mouse") {
              select(level, item, element);
            }
          });

        } else {
          element.href = item.url;
        }

        columns[level].appendChild(element);
      });
    }

    render(0, items);

    const firstGroup = items.find(item => item.children);
    const firstButton = columns[0].querySelector("button");

    if (firstGroup && firstButton) {
      select(0, firstGroup, firstButton);
    }

    folder.appendChild(menu);
    folder.style.setProperty("--don-cols", count);
    folder.classList.add("don-nav-folder");

    function positionMenu() {
      const rect = trigger.parentElement.getBoundingClientRect();
      if (!rect.width) return;

      const width = Math.min(count * 200 + 20, window.innerWidth - 32);
      const shift = Math.min(
        0, window.innerWidth - rect.left - width - 16
      );

      folder.style.setProperty("--don-left", shift + "px");
    }

    positionMenu();
    trigger.parentElement.addEventListener("pointerenter", positionMenu);
    trigger.parentElement.addEventListener("focusin", positionMenu);
    window.addEventListener("resize", positionMenu);

    menu.addEventListener("keydown", function (event) {
      if (event.key === "Escape") trigger.focus();
    });
  }

  /* Mobile accordion navigation */

  function buildMobile(folder, items) {
    const content = folder.querySelector(
      ".header-menu-nav-folder-content"
    );

    if (!content || content.classList.contains("don-nav-mobile")) return;

    const tree = document.createElement("div");
    tree.className = "don-mobile-tree";

    function addItems(container, entries) {
      entries.forEach(function (item) {

        if (item.children) {
          const details = document.createElement("details");
          const summary = document.createElement("summary");
          const children = document.createElement("div");

          summary.textContent = item.name;
          children.className = "don-mobile-children";

          addItems(children, item.children);

          details.appendChild(summary);
          details.appendChild(children);
          container.appendChild(details);

        } else {
          const link = document.createElement("a");
          link.href = item.url;
          link.textContent = item.name;
          container.appendChild(link);
        }
      });
    }

    addItems(tree, items);

    content.appendChild(tree);
    content.classList.add("don-nav-mobile");

    function updateTabStops() {
      const isActive = folder.classList.contains(
        "header-menu-nav-folder--active"
      );

      tree.querySelectorAll("a, summary").forEach(function (element) {
        if (isActive) {
          element.removeAttribute("tabindex");
        } else {
          element.setAttribute("tabindex", "-1");
        }
      });
    }

    updateTabStops();

    new MutationObserver(updateTabStops).observe(folder, {
      attributes: true,
      attributeFilter: ["class"]
    });
  }

  /* Replace native Highlights dropdown with a direct link */

  function addReplacement(original, item, mobile) {
    if (original.dataset.donReplaced) return;

    const wrapper = document.createElement("div");
    const link = document.createElement("a");

    link.href = item.url;

    if (mobile) {
      wrapper.className =
        "container header-menu-nav-item header-menu-nav-item--collection";

      const label = document.createElement("div");
      label.className = "header-menu-nav-item-content";
      label.textContent = item.name.toUpperCase();
      link.appendChild(label);

    } else {
      wrapper.className =
        "header-nav-item header-nav-item--collection";

      link.textContent = item.name.toUpperCase();
      link.setAttribute("data-animation-role", "header-element");
    }

    if (location.pathname === item.url) {
      wrapper.classList.add(
        mobile ? "header-menu-nav-item--active" : "header-nav-item--active"
      );
    }

    wrapper.appendChild(link);
    original.before(wrapper);

    // Keep the original in place as a fallback.
    original.dataset.donReplaced = "true";
    original.style.setProperty("display", "none", "important");
  }

  /* Website search */

  function createSearchForm(mobile) {
    const form = document.createElement("form");
    form.className = "don-header-search " +
      (mobile
        ? "don-header-search--mobile"
        : "don-header-search--desktop");

    form.action = "/search";
    form.method = "get";
    form.setAttribute("role", "search");
    form.setAttribute("aria-label", "Website search");

    const input = document.createElement("input");

    input.type = "search";
    input.name = "q";
    input.placeholder = "Search...";
    input.setAttribute("aria-label", "Search the website");
    input.autocomplete = "off";
    input.required = true;

    if (path === "/search") {
      input.value =
        new URLSearchParams(location.search).get("q") || "";
    }

    const button = document.createElement("button");
    button.type = "submit";
    button.setAttribute("aria-label", "Search");

    const icon = document.createElement("span");
    icon.className = "don-search-icon";
    icon.setAttribute("aria-hidden", "true");

    button.appendChild(icon);
    form.appendChild(input);
    form.appendChild(button);

    form.addEventListener("submit", function (event) {
      input.value = input.value.trim();

      if (!input.value) {
        event.preventDefault();
        input.focus();
      }
    });

    return form;
  }

  function buildSearch() {

    /* Desktop search */

    document.querySelectorAll(
      "#header .header-display-desktop .header-actions--right"
    ).forEach(function (container) {

      if (container.querySelector(".don-header-search")) return;

      const form = createSearchForm(false);

      container.classList.add("don-search-actions");
      container.appendChild(form);
    });

    /* Mobile search */

    document.querySelectorAll(
      '#header .header-menu-nav-folder[data-folder="root"]'
    ).forEach(function (folder) {

      const container = folder.querySelector(
        ".header-menu-nav-wrapper"
      );

      if (!container || container.querySelector(".don-header-search")) {
        return;
      }

      const form = createSearchForm(true);
      container.prepend(form);

      function updateSearchTabStops() {
        const isActive = folder.classList.contains(
          "header-menu-nav-folder--active"
        );

        form.querySelectorAll("input, button").forEach(function (element) {
          if (isActive) {
            element.removeAttribute("tabindex");
          } else {
            element.setAttribute("tabindex", "-1");
          }
        });
      }

      updateSearchTabStops();

      new MutationObserver(updateSearchTabStops).observe(folder, {
        attributes: true,
        attributeFilter: ["class"]
      });
    });
  }

  function initialise(config) {
    const menus = config.menus || {};
    const replacements = config.replacementLinks || {};

    Object.values(menus).forEach(function (items) {
      if (!validateItems(items)) {
        throw new Error("Invalid navigation configuration");
      }
    });

    document.querySelectorAll(
      "#header .header-nav-folder-title[data-href]"
    ).forEach(function (trigger, index) {

      const key = trigger.dataset.href;

      if (menus[key]) {
        buildDesktop(trigger, menus[key], index);
      }

      if (replacements[key] && validUrl(replacements[key].url)) {
        addReplacement(trigger.parentElement, replacements[key], false);
      }
    });

    document.querySelectorAll(
      "#header .header-menu-nav-folder[data-folder]"
    ).forEach(function (folder) {

      const key = folder.dataset.folder;

      if (menus[key]) {
        buildMobile(folder, menus[key]);
      }
    });

    document.querySelectorAll(
      "#header .header-menu-nav-item a[data-folder-id]"
    ).forEach(function (link) {

      const key = link.dataset.folderId;

      if (replacements[key] && validUrl(replacements[key].url)) {
        addReplacement(link.parentElement, replacements[key], true);
      }
    });

    buildSearch();
  }

  /* Load navigation files and initialise */

  Promise.all([
    ready(),
    loadStyles(),
    fetch(new URL("navigation.json", base), {
      cache: "no-cache"
    }).then(function (response) {
      if (!response.ok) throw new Error("Navigation data unavailable");
      return response.json();
    })
  ]).then(function (results) {
    initialise(results[2]);
  }).catch(function (error) {
    console.warn("Duchess navigation:", error);
    window.donNavigationLoaded = false;
  });

})();


/* Duchess of Neverland – Search result excerpts */

(function () {
  "use strict";

  // Only run on the search results page.
  if (location.pathname.replace(/\/+$/, "") !== "/search") {
    return;
  }

  const script = document.currentScript;

  if (!script || !script.src) return;

  const base = new URL(".", script.src);

  if (window.donSearchExcerptsLoaded) return;
  window.donSearchExcerptsLoaded = true;

  fetch(new URL("excerpts.json", base), {
    cache: "no-cache"
  })
    .then(function (response) {
      if (!response.ok) {
        throw new Error("Excerpts unavailable");
      }

      return response.json();
    })
    .then(function (data) {

      const excerpts = data.items || {};

      function updateResults() {

        document.querySelectorAll(
          '.search-results .search-result[data-url^="/home/"]'
        ).forEach(function (result) {

          const path = new URL(
            result.dataset.url,
            location.origin
          ).pathname.replace(/\/+$/, "");

          const article = excerpts[path];

          if (!article || !article.excerpt) return;

          const title = result.querySelector(".sqs-title");

          if (!title || !title.parentElement) return;

          const description = title.parentElement.querySelector(
            ":scope > .sqs-content"
          );

          if (!description) return;

          if (description.textContent !== article.excerpt) {
            description.textContent = article.excerpt;
          }

          description.classList.add("don-search-excerpt");
        });
      }

      let scheduled = false;

      function scheduleUpdate() {
        if (scheduled) return;

        scheduled = true;

        requestAnimationFrame(function () {
          scheduled = false;
          updateResults();
        });
      }

      function initialise() {
        updateResults();

        new MutationObserver(scheduleUpdate).observe(
          document.body,
          {
            childList: true,
            subtree: true
          }
        );
      }

      if (document.readyState === "loading") {
        document.addEventListener(
          "DOMContentLoaded",
          initialise,
          { once: true }
        );
      } else {
        initialise();
      }

    })
    .catch(function (error) {
      console.warn("Duchess search excerpts:", error);
    });

})();
