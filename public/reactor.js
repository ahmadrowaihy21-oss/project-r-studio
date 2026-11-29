// Normalized coordinates keep the hologram registered to the reactor artwork at both resolutions.
const center = { x: .478, y: .395 };
const tau = Math.PI * 2;

function drawOrbitField(ctx, width, height, phase, yaw) {
  ctx.clearRect(0, 0, width, height);
  ctx.save();
  ctx.translate(width * center.x, height * center.y);
  ctx.globalCompositeOperation = 'lighter';

  // Rotate sampled 3D ellipses, then project their depth onto the image plane.
  const coreRadius = width * .116;
  for (let track = 0; track < 4; track++) {
    const tilt = .74 + track * .21;
    const rotation = yaw + phase * .22 + track * Math.PI / 4;
    const sinR = Math.sin(rotation), cosR = Math.cos(rotation);
    ctx.beginPath();
    for (let i = 0; i <= 72; i++) {
      const angle = i / 72 * tau;
      const x = Math.cos(angle) * coreRadius;
      const y = Math.sin(angle) * coreRadius * Math.cos(tilt);
      const z = Math.sin(angle) * coreRadius * Math.sin(tilt);
      const perspective = width / (width - z);
      const px = (x * cosR - y * sinR) * perspective;
      const py = (x * sinR + y * cosR) * perspective;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.strokeStyle = 'rgba(223,172,255,.52)';
    ctx.lineWidth = Math.max(.7, width / 830);
    ctx.stroke();
  }

  // Instrument arcs on the inner chassis make direct manipulation visible.
  const r = width * .187;
  for (let i = 0; i < 3; i++) {
    const a = phase * .32 + yaw + i * tau / 3;
    ctx.beginPath();
    ctx.arc(0, 0, r, a, a + .44);
    ctx.strokeStyle = 'rgba(210,150,255,.66)';
    ctx.lineWidth = Math.max(1, width / 390);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(Math.cos(a) * r, Math.sin(a) * r, Math.max(1.4, width * .003), 0, tau);
    ctx.fillStyle = '#f1d9ff';
    ctx.fill();
  }

  const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, coreRadius * 1.45);
  glow.addColorStop(0, 'rgba(245,216,255,.30)');
  glow.addColorStop(.45, 'rgba(163,64,255,' + (.12 + .04 * Math.sin(phase * 1.5)) + ')');
  glow.addColorStop(1, 'transparent');
  ctx.fillStyle = glow;
  ctx.fillRect(-r, -r, r * 2, r * 2);
  ctx.restore();
}

export function setupReactor(scene) {
  const view = scene.querySelector('.viewport');
  const rig = scene.querySelector('.rig');
  const canvas = scene.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const preference = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = preference.matches;
  let visible = true, frame = 0, previous = 0, phase = .7;
  let width = 0, height = 0, yaw = 0, lookX = 0, lookY = 0;
  let pointer = null, origin = 0, initialYaw = 0;

  function paint() {
    const tiltX = paused ? 0 : -lookY * 2.8;
    const tiltY = paused ? 0 : lookX * 4.5 + Math.sin(yaw) * 3.5;
    rig.style.transform = 'rotateX(' + tiltX + 'deg) rotateY(' + tiltY + 'deg)';
    drawOrbitField(ctx, width, height, phase, yaw);
  }
  function tick(now) {
    frame = 0;
    // A 30 fps cap and an off-screen stop keep the intake and scrolling light.
    if (!previous || now - previous >= 32) {
      if (previous) phase += Math.min(now - previous, 80) / 1000;
      previous = now;
      paint();
    }
    frame = requestAnimationFrame(tick);
  }
  function playback() {
    cancelAnimationFrame(frame);
    frame = previous = 0;
    if (width) paint();
    if (visible && !paused && !document.hidden) frame = requestAnimationFrame(tick);
  }
  function sizeCanvas() {
    width = rig.offsetWidth;
    height = rig.offsetHeight;
    const scale = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    if (width) paint();
  }
  new ResizeObserver(sizeCanvas).observe(rig);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    playback();
  }).observe(scene);
  document.addEventListener('visibilitychange', playback);
  preference.addEventListener('change', () => {
    paused = preference.matches;
    playback();
  });

  view.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    pointer = event.pointerId;
    origin = event.clientX;
    initialYaw = yaw;
    view.setPointerCapture(pointer);
  });
  view.addEventListener('pointermove', event => {
    if (!event.isPrimary) return;
    if (event.pointerId === pointer) yaw = initialYaw + (event.clientX - origin) / view.clientWidth * tau;
    if (event.pointerType === 'mouse' || event.pointerId === pointer) {
      const rect = view.getBoundingClientRect();
      lookX = Math.max(-1, Math.min(1, (event.clientX - rect.left) / rect.width * 2 - 1));
      lookY = Math.max(-1, Math.min(1, (event.clientY - rect.top) / rect.height * 2 - 1));
    }
    if (paused && event.pointerId === pointer) paint();
  });
  function resetLook() {
    lookX = lookY = 0;
  }
  view.addEventListener('lostpointercapture', () => {
    pointer = null;
    resetLook();
  });
  view.addEventListener('pointerleave', () => { if (pointer === null) resetLook(); });
  view.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    yaw += event.key === 'ArrowLeft' ? -.25 : .25;
    paint();
  });
  sizeCanvas();
  playback();
}
