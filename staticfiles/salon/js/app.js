document.addEventListener('DOMContentLoaded', () => {
  // Light / Dark theme toggle
  const themeToggle = document.querySelector('[data-theme-toggle]');
  const themeLabel = document.querySelector('[data-theme-label]');
  const rootEl = document.documentElement;

  const syncThemeUI = (theme) => {
    const isDark = theme === 'dark';
    rootEl.setAttribute('data-theme', theme);
    if (themeToggle) {
      themeToggle.setAttribute('aria-pressed', String(isDark));
      themeToggle.setAttribute('title', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    }
    if (themeLabel) {
      themeLabel.textContent = isDark ? 'Light' : 'Dark';
    }
  };

  syncThemeUI(rootEl.getAttribute('data-theme') || 'light');

  themeToggle?.addEventListener('click', () => {
    const current = rootEl.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    const next = current === 'dark' ? 'light' : 'dark';
    try {
      localStorage.setItem('ess-theme', next);
    } catch (_) {}
    syncThemeUI(next);
  });

  // Mobile menu toggle
  const navToggle = document.querySelector('[data-nav-toggle]');
  const navLinks = document.querySelector('[data-nav-links]');
  if (navToggle && navLinks) {
    const closeNav = () => {
      navLinks.classList.remove('open');
      navToggle.setAttribute('aria-expanded', 'false');
    };

    navToggle.addEventListener('click', (event) => {
      event.stopPropagation();
      const isOpen = navLinks.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', String(isOpen));
    });

    navLinks.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', closeNav);
    });

    document.addEventListener('click', (event) => {
      if (navLinks.classList.contains('open') && !navLinks.contains(event.target) && !navToggle.contains(event.target)) {
        closeNav();
      }
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && navLinks.classList.contains('open')) {
        closeNav();
      }
    });
  }

  // Dismissible flash banners (with gentle auto-dismiss)
  document.querySelectorAll('[data-flash-close]').forEach((btn) => {
    const item = btn.closest('.flash-item');
    btn.addEventListener('click', () => item?.remove());
    setTimeout(() => item?.remove(), 6500);
  });

  // Lookbook Lightbox
  const lightbox = document.getElementById('lookbook-lightbox');
  if (lightbox) {
    const lbImg = lightbox.querySelector('[data-lb-img]');
    const lbTitle = lightbox.querySelector('[data-lb-title]');
    const lbCaption = lightbox.querySelector('[data-lb-caption]');
    const lbClose = lightbox.querySelector('[data-lb-close]');

    document.querySelectorAll('[data-gallery-card]').forEach((card) => {
      card.addEventListener('click', () => {
        lbImg.src = card.dataset.image;
        lbImg.alt = card.dataset.title;
        lbTitle.textContent = card.dataset.title;
        lbCaption.textContent = card.dataset.caption || '';
        lightbox.classList.add('open');
      });
    });

    const closeLightbox = () => lightbox.classList.remove('open');
    lbClose?.addEventListener('click', closeLightbox);
    lightbox.addEventListener('click', (event) => {
      if (event.target === lightbox) closeLightbox();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && lightbox.classList.contains('open')) {
        closeLightbox();
      }
    });
  }

  // Interactive Booking Slot Loader & Live Summary
  const bookingRoot = document.querySelector('[data-booking-root]');
  if (bookingRoot) {
    const slotsApiUrl = bookingRoot.dataset.slotsUrl;
    const serviceSelect = document.getElementById('id_service');
    const stylistSelect = document.getElementById('id_stylist');
    const dateInput = document.getElementById('id_appointment_date');
    const timeHidden = document.getElementById('id_appointment_time');
    const slotsContainer = document.getElementById('slots-container');

    const summaryService = document.getElementById('summary-service');
    const summaryDuration = document.getElementById('summary-duration');
    const summaryStylist = document.getElementById('summary-stylist');
    const summaryDate = document.getElementById('summary-date');
    const summaryTime = document.getElementById('summary-time');
    const summaryPrice = document.getElementById('summary-price');

    let serviceCatalog = {};
    try {
      serviceCatalog = JSON.parse(document.getElementById('service-catalog-json').textContent);
    } catch (_) {
      serviceCatalog = {};
    }

    const updateSummary = () => {
      const svc = serviceCatalog[serviceSelect?.value];
      if (summaryService) summaryService.textContent = svc ? svc.name : 'Select a treatment';
      if (summaryDuration) summaryDuration.textContent = svc ? svc.duration : '—';
      if (summaryPrice) summaryPrice.textContent = svc ? `₹${svc.price}` : '—';

      if (summaryStylist && stylistSelect) {
        const selectedOption = stylistSelect.options[stylistSelect.selectedIndex];
        summaryStylist.textContent = selectedOption ? selectedOption.text : 'First Available';
      }
      if (summaryDate && dateInput) {
        summaryDate.textContent = dateInput.value || 'Choose a date';
      }
    };

    const selectSlot = (slotBtn, slotLabel) => {
      slotsContainer.querySelectorAll('.slot-btn').forEach((btn) => btn.classList.remove('selected'));
      slotBtn.classList.add('selected');
      timeHidden.value = slotBtn.dataset.value;
      if (summaryTime) summaryTime.textContent = slotLabel;
    };

    const loadSlots = async () => {
      if (!serviceSelect?.value || !dateInput?.value) {
        slotsContainer.innerHTML = '<div class="slots-status">Select a treatment and date to view open studio times.</div>';
        return;
      }

      slotsContainer.innerHTML = '<div class="slots-status">Checking artist availability...</div>';
      const params = new URLSearchParams({
        date: dateInput.value,
        service_id: serviceSelect.value,
        stylist_id: stylistSelect?.value || '',
      });

      try {
        const response = await fetch(`${slotsApiUrl}?${params.toString()}`);
        const data = await response.json();

        if (!response.ok) {
          slotsContainer.innerHTML = `<div class="slots-status">${data.error || 'Unable to fetch times.'}</div>`;
          return;
        }

        if (data.closed) {
          timeHidden.value = '';
          if (summaryTime) summaryTime.textContent = 'Closed (Monday)';
          slotsContainer.innerHTML = `<div class="slots-status">${data.message}</div>`;
          return;
        }

        if (!data.slots || data.slots.length === 0) {
          timeHidden.value = '';
          if (summaryTime) summaryTime.textContent = 'No slots';
          slotsContainer.innerHTML = '<div class="slots-status">No remaining slots are available for this date. Please select another day.</div>';
          return;
        }

        const grid = document.createElement('div');
        grid.className = 'slots-grid';
        let preservedMatch = null;

        data.slots.forEach((slot) => {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'slot-btn';
          btn.dataset.value = slot.value;
          btn.textContent = slot.label;
          btn.disabled = !slot.available;

          if (slot.available && timeHidden.value === slot.value) {
            preservedMatch = { btn, label: slot.label };
          }

          btn.addEventListener('click', () => selectSlot(btn, slot.label));
          grid.appendChild(btn);
        });

        slotsContainer.innerHTML = '';
        slotsContainer.appendChild(grid);

        if (preservedMatch) {
          selectSlot(preservedMatch.btn, preservedMatch.label);
        } else {
          const firstOpen = grid.querySelector('.slot-btn:not(:disabled)');
          if (firstOpen) {
            selectSlot(firstOpen, firstOpen.textContent);
          } else {
            timeHidden.value = '';
            if (summaryTime) summaryTime.textContent = 'Fully booked';
          }
        }
      } catch (_) {
        slotsContainer.innerHTML = '<div class="slots-status">Connection issue while checking times. Please try again.</div>';
      }
    };

    [serviceSelect, stylistSelect, dateInput].forEach((el) => {
      el?.addEventListener('change', () => {
        updateSummary();
        loadSlots();
      });
    });

    updateSummary();
    loadSlots();
  }
});
