document.addEventListener('DOMContentLoaded', () => {
  const toggleBtn = document.querySelector('.menu-toggle');
  const header = document.querySelector('.navbar');

  toggleBtn.addEventListener('click', () => {
    header.classList.toggle('nav-open');
  });
});