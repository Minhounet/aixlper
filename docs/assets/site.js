// Shared by the English and the French page.
const [copy, copied, select] = document.documentElement.lang === "fr" ? ["Copier", "Copié", "À sélectionner"] : ["Copy", "Copied", "Select it"];
if (navigator.clipboard) for (const box of document.querySelectorAll(".cmd")) {
  const b = document.createElement("button"), text = box.firstElementChild.textContent;
  b.type = "button"; b.textContent = copy; b.setAttribute("aria-live", "polite");
  b.onclick = () => navigator.clipboard.writeText(text).then(() => copied, () => select).then(t => { b.textContent = t; setTimeout(() => b.textContent = copy, 1800); });
  box.append(b);
}
