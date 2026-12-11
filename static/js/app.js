document.addEventListener("DOMContentLoaded", () => {
  const forms = document.querySelectorAll("form[data-validate]");
  forms.forEach((form) => {
    form.addEventListener("submit", (e) => {
      let ok = true;
      form.querySelectorAll("[data-required]").forEach((input) => {
        const group = input.closest(".form-group");
        const err = group?.querySelector(".field-error");
        const empty = !String(input.value || "").trim();
        if (empty) {
          ok = false;
          group?.classList.add("invalid");
          if (err) err.textContent = "This field is required.";
        } else {
          group?.classList.remove("invalid");
        }
      });

      const phone = form.querySelector('input[name="phone"]');
      if (phone && phone.value.trim()) {
        const digits = phone.value.replace(/\D/g, "");
        const group = phone.closest(".form-group");
        const err = group?.querySelector(".field-error");
        if (digits.length < 10) {
          ok = false;
          group?.classList.add("invalid");
          if (err) err.textContent = "Enter at least 10 digits.";
        }
      }

      const party = form.querySelector('input[name="party_size"]');
      if (party && party.value) {
        const n = parseInt(party.value, 10);
        const group = party.closest(".form-group");
        const err = group?.querySelector(".field-error");
        if (isNaN(n) || n < 1 || n > 20) {
          ok = false;
          group?.classList.add("invalid");
          if (err) err.textContent = "Party size must be 1–20.";
        }
      }

      if (!ok) e.preventDefault();
    });
  });

  document.querySelectorAll(".flash").forEach((el) => {
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.4s";
      setTimeout(() => el.remove(), 400);
    }, 5000);
  });

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const msg = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(msg)) e.preventDefault();
    });
  });
});