// Decorative sky. All positions are deterministic so each step keeps the same backdrop.
const stars = Array.from({ length: 137 }, (_, i) => ({
  x: (i * 173.7 + i * i * 0.73) % 500,
  y: (i * i * 13.37 + i * 18.5) % 620,
  size: i % 9 === 0 ? 1.35 : 0.65,
}));
export function Orbit() {
  return (
    <svg
      className="pointer-events-none absolute inset-0 h-full w-full"
      viewBox="0 0 500 660"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <radialGradient id="orion-sky" cx=".35" cy=".42" r=".65">
          <stop stopColor="var(--orion-blue)" />
          <stop offset=".56" stopColor="var(--orion-deep)" />
          <stop offset="1" stopColor="var(--orion-night)" />
        </radialGradient>
        <radialGradient id="orion-limb" cx=".54" cy=".55" r=".56">
          <stop offset=".6" stopColor="var(--orion-night)" />
          <stop offset=".84" stopColor="var(--orion-deep)" />
          <stop offset=".955" stopColor="var(--orion-blue)" />
          <stop offset=".994" stopColor="var(--orion-ice)" />
          <stop offset="1" stopColor="white" />
        </radialGradient>
        <linearGradient id="orion-halo" x2=".05" y2="1">
          <stop stopColor="var(--orion-ice)" stopOpacity="0" />
          <stop offset=".75" stopColor="var(--orion-ice)" stopOpacity=".2" />
          <stop offset="1" stopColor="var(--orion-ice)" stopOpacity=".83" />
        </linearGradient>
        <linearGradient id="orion-base" x2="0" y2="1">
          <stop offset=".38" stopColor="var(--orion-night)" stopOpacity="0" />
          <stop offset=".71" stopColor="var(--orion-night)" stopOpacity=".92" />
          <stop offset="1" stopColor="var(--orion-night)" />
        </linearGradient>
        <path id="orion-star" d="M0-11Q1-1 9 0Q1 1 0 11Q-1 1-9 0Q-1-1 0-11" />
      </defs>
      <path fill="url(#orion-sky)" d="M0 0H500V660H0Z" />
      <g fill="white">
        {stars.map(({ x, y, size }, i) => (
          <circle key={i} cx={x} cy={y} r={size} opacity={0.25 + (i % 6) / 8} />
        ))}
        <use href="#orion-star" x="127" y="134" />
        <use href="#orion-star" x="414" y="90" />
        <use href="#orion-star" x="331" y="291" />
      </g>
      <g transform="rotate(-18 240 230)" stroke="var(--orion-ice)" fill="none">
        <ellipse cx="228" cy="235" rx="320" ry="118" strokeOpacity=".25" />
        <ellipse cx="228" cy="235" rx="302" ry="105" strokeOpacity=".56" />
        <ellipse cx="228" cy="235" rx="345" ry="137" strokeOpacity=".42" strokeDasharray="1 7" />
        <circle cx="345" cy="138" r="5" fill="var(--orion-ice)" />
        <circle cx="345" cy="138" r="11" strokeOpacity=".35" />
      </g>
      <g transform="rotate(-13 250 350)">
        <circle cx="420" cy="1022" r="801" fill="url(#orion-halo)" />
        <circle
          cx="420"
          cy="1022"
          r="736"
          fill="url(#orion-limb)"
          stroke="var(--orion-ice)"
          strokeWidth="2"
        />
      </g>
      <path fill="url(#orion-base)" d="M0 0H500V660H0Z" />
    </svg>
  );
}
