document.addEventListener("DOMContentLoaded", () => {
  const search = document.querySelector(".search input");
  if (search) search.addEventListener("keydown", (event) => {
    if (event.key === "Escape") search.value = "";
  });
});
