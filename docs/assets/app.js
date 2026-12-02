(() => {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector("#site-nav");

  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });

    nav.addEventListener("click", (event) => {
      if (event.target.closest("a")) {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  document.querySelectorAll("main pre").forEach((pre) => {
    if (pre.closest(".code-shell")) {
      return;
    }

    const shell = document.createElement("div");
    shell.className = "code-shell";
    pre.parentNode.insertBefore(shell, pre);
    shell.appendChild(pre);

    const button = document.createElement("button");
    button.type = "button";
    button.className = "copy-btn";
    button.textContent = "copy";

    button.addEventListener("click", async () => {
      const code = pre.querySelector("code");
      const text = (code || pre).innerText;

      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "copied";
      } catch {
        button.textContent = "failed";
      }

      window.setTimeout(() => {
        button.textContent = "copy";
      }, 1600);
    });

    shell.appendChild(button);
  });

  const year = document.querySelector("#year");
  if (year) {
    year.textContent = String(new Date().getFullYear());
  }
})();
