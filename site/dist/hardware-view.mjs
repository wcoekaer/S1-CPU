// Coordinates are in millimetres on the Rev A KiCad A0 sheet.
const regions = {
  control: [85.09, 101.6, 83],
  scratch: [816.61, 101.6, 83],
  bus: [572.77, 228.6, 83],
  divider: [816.61, 355.6, 83],
  oscillator: [85.09, 482.6, 83],
  header1: [816.61, 482.6, 83],
  header2: [938.53, 482.6, 83]
};
let initialized = false;

export function showSchematic() {
  if (initialized) return;
  initialized = true;

  const viewer = document.getElementById('schematic-canvas');
  const drawing = document.getElementById('schematic-drawing');
  const region = document.getElementById('schematic-region');
  const closer = document.getElementById('schematic-in');
  const farther = document.getElementById('schematic-out');
  const sheetWidth = drawing.width.baseVal.value;
  const sheetHeight = drawing.height.baseVal.value;
  let centerX, centerY, scale;
  let pointer = null;

  function fitScale() {
    return Math.min(viewer.clientWidth / sheetWidth, viewer.clientHeight / sheetHeight);
  }
  function clampCenter(value, span, sheetSpan) {
    if (span >= sheetSpan) return sheetSpan / 2;
    return Math.min(sheetSpan - span / 2, Math.max(span / 2, value));
  }
  function paint() {
    if (!viewer.clientWidth || !viewer.clientHeight) return;
    scale = Math.max(fitScale(), Math.min(40, scale));
    const width = viewer.clientWidth / scale;
    const height = viewer.clientHeight / scale;
    centerX = clampCenter(centerX, width, sheetWidth);
    centerY = clampCenter(centerY, height, sheetHeight);
    viewer.setAttribute('viewBox', [centerX - width / 2, centerY - height / 2, width, height].join(' '));
    closer.disabled = scale >= 40;
    farther.disabled = scale <= fitScale();
  }
  function jump(name) {
    if (!viewer.clientWidth || !viewer.clientHeight) return;
    region.value = name;
    if (name === 'sheet') {
      centerX = sheetWidth / 2;
      centerY = sheetHeight / 2;
      scale = fitScale();
    } else {
      const [x, y, width] = regions[name];
      centerX = x;
      centerY = y;
      scale = Math.min(viewer.clientWidth / width, viewer.clientHeight / 55);
    }
    paint();
  }
  function zoom(factor) {
    region.value = '';
    scale *= factor;
    paint();
  }
  function pan(dx, dy) {
    region.value = '';
    centerX += dx / scale;
    centerY += dy / scale;
    paint();
  }

  drawing.setAttribute('href', drawing.dataset.src);
  region.addEventListener('change', () => jump(region.value));
  closer.addEventListener('click', () => zoom(1.7));
  farther.addEventListener('click', () => zoom(1 / 1.7));
  document.getElementById('schematic-fit').addEventListener('click', () => jump('sheet'));
  viewer.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    viewer.setPointerCapture(event.pointerId);
    pointer = { id: event.pointerId, x: event.clientX, y: event.clientY };
    viewer.classList.add('dragging');
  });
  viewer.addEventListener('pointermove', event => {
    if (pointer?.id !== event.pointerId) return;
    pan(pointer.x - event.clientX, pointer.y - event.clientY);
    pointer.x = event.clientX;
    pointer.y = event.clientY;
  });
  viewer.addEventListener('lostpointercapture', () => {
    pointer = null;
    viewer.classList.remove('dragging');
  });
  const directions = { ArrowUp: [0, -60], ArrowDown: [0, 60], ArrowLeft: [-60, 0], ArrowRight: [60, 0] };
  viewer.addEventListener('keydown', event => {
    if (!Object.hasOwn(directions, event.key) || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    pan(...directions[event.key]);
  });
  new ResizeObserver(() => region.value ? jump(region.value) : paint()).observe(viewer);
  jump('control');
}
