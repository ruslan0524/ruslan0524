// Tanishtiruv sahifasi: tablar va ariza oynasi. JavaScript bo'lmasa ham sahifa ishlaydi
// (hamma bo'limlar ko'rinadi, forma oddiy POST bilan yuboriladi).

const tabs = [...document.querySelectorAll('[role="tab"]')];
const tabBar = document.getElementById('bolimlar');

const selectTab = (tab) => {
  for (const item of tabs) {
    const active = item === tab;
    item.setAttribute('aria-selected', String(active));
    item.tabIndex = active ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !active;
  }
};

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener('click', () => {
    selectTab(tab);
    // yopishgan holatda almashtirilsa, yangi bo'lim boshidan ko'rinsin
    if (tabBar.getBoundingClientRect().top <= 0) tabBar.scrollIntoView();
  });
  tab.addEventListener('keydown', (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    const next = tabs[(index + step + tabs.length) % tabs.length];
    next.focus();
    selectTab(next);
  });
}
if (tabs.length) selectTab(tabs[0]);

const dialog = document.getElementById('yozilish');
const form = dialog.querySelector('form');
const okBox = dialog.querySelector('[data-ok]');
const errorBox = dialog.querySelector('[data-errors]');
const submitButton = form.querySelector('[type="submit"]');

const showErrors = (messages) => {
  errorBox.replaceChildren(...messages.map((text) => Object.assign(document.createElement('li'), { textContent: text })));
  errorBox.hidden = messages.length === 0;
};

const openDialog = (course) => {
  if (!okBox.hidden) {  // oldingi ariza yuborilgan: forma qaytadan bo'sh ochiladi
    form.reset();
    okBox.hidden = true;
    form.hidden = false;
  }
  showErrors([]);
  if (course !== undefined) form.elements.course.value = course;
  if (!dialog.open) dialog.showModal();
};

for (const link of document.querySelectorAll('[data-apply]')) {
  link.addEventListener('click', (event) => {
    event.preventDefault();
    openDialog(link.dataset.course);
  });
}
dialog.querySelector('[data-close]').addEventListener('click', (event) => {
  event.preventDefault();
  dialog.close();
});
dialog.addEventListener('click', (event) => {
  if (event.target === dialog) dialog.close();  // fon bosildi
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  submitButton.disabled = true;
  showErrors([]);
  try {
    const response = await fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
    if (response.status === 429) {
      showErrors(["Juda ko'p urinish. Bir necha daqiqadan keyin qayta urinib ko'ring."]);
    } else {
      const data = await response.json();
      if (data.ok) {
        okBox.hidden = false;
        form.hidden = true;
      } else {
        showErrors(data.errors);
      }
    }
  } catch {
    showErrors(["Yuborib bo'lmadi. Internetni tekshirib, qayta urinib ko'ring."]);
  } finally {
    submitButton.disabled = false;
  }
});

// Server oynani ochiq qaytargan bo'lsa (xato yoki ?fan=), uni modal ko'rinishga o'tkazamiz
if (dialog.open) {
  dialog.close();
  dialog.showModal();
}
