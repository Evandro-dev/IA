export function createAttachmentCarouselLayout({ isLoop }) {
  const root = document.createElement('div');
  root.className = 'image-carousel';
  root.role = 'region';
  root.setAttribute('aria-roledescription', 'carousel');
  root.setAttribute('aria-label', 'Carrossel de anexos');
  root.tabIndex = 0;
  root.classList.toggle('image-carousel--single', !isLoop);

  const stage = document.createElement('div');
  stage.className = 'carousel-stage';

  const viewport = document.createElement('div');
  viewport.className = 'carousel-viewport';

  const scroller = document.createElement('div');
  scroller.className = 'carousel-scroller';
  viewport.appendChild(scroller);

  const dots = document.createElement('div');
  dots.className = 'carousel-dots';

  const rail = document.createElement('div');
  rail.className = 'carousel-rail';

  const leftHit = document.createElement('div');
  leftHit.className = 'carousel-hit carousel-hit--left';

  const rightHit = document.createElement('div');
  rightHit.className = 'carousel-hit carousel-hit--right';

  const prevBtn = document.createElement('button');
  prevBtn.className = 'nav prev';
  prevBtn.type = 'button';
  prevBtn.setAttribute('aria-label', 'Anterior');
  prevBtn.disabled = !isLoop;
  prevBtn.innerHTML = `
    <svg viewBox="0 0 17 17" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
      <g transform="translate(17 0) scale(-1 1)">
        <path class="carousel-icon-path"
              d="M6.113 15.495c-.582.581-2.103.9-2.103-1.001V1.506c0-1.839 1.521-1.582 2.103-1l6.444 6.442a1.49 1.49 0 0 1 0 2.104z"
              fill="currentColor" fill-rule="evenodd"></path>
      </g>
    </svg>
  `;

  const nextBtn = document.createElement('button');
  nextBtn.className = 'nav next';
  nextBtn.type = 'button';
  nextBtn.setAttribute('aria-label', 'Proxima');
  nextBtn.disabled = !isLoop;
  nextBtn.innerHTML = `
    <svg viewBox="0 0 17 17" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
      <path class="carousel-icon-path"
            d="M6.113 15.495c-.582.581-2.103.9-2.103-1.001V1.506c0-1.839 1.521-1.582 2.103-1l6.444 6.442a1.49 1.49 0 0 1 0 2.104z"
            fill="currentColor" fill-rule="evenodd"></path>
    </svg>
  `;

  leftHit.appendChild(prevBtn);
  rightHit.appendChild(nextBtn);
  rail.append(leftHit, rightHit);
  stage.append(viewport, dots);
  root.append(stage, rail);

  return {
    root,
    viewport,
    scroller,
    dots,
    leftHit,
    rightHit,
    prevBtn,
    nextBtn,
  };
}
