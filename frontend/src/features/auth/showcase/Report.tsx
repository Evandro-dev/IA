const reports = [
  ['Evolução das vendas', 'text-indigo-500', 'line'],
  ['Fontes de energia', 'text-teal-500', 'ring'],
  ['Demanda por região', 'text-orange-500', 'bar'],
  ['Fases da pesquisa', 'text-violet-500', 'bar'],
  ['Hábitos de leitura', 'text-blue-500', 'ring'],
  ['Consumo mensal', 'text-emerald-500', 'line'],
] as const;

export function Report({ index }: { index: number }) {
  const [title, color, chart] = reports[index] ?? reports[0];
  const series =
    index % 2 ? [16, 35, 23, 39, 27, 20, 29, 43, 31, 46] : [42, 17, 23, 34, 15, 29, 25, 32, 39, 26];
  return (
    <div className="flex size-full flex-col gap-[3cqw] p-[6cqw]">
      <div className="flex items-center justify-between text-[5.5cqw] font-semibold">
        {title}
        <span className={'text-[3cqw] ' + color}>0{index + 1} / 06</span>
      </div>
      <div className="flex min-h-0 flex-1 items-center gap-[5cqw]">
        <svg viewBox="0 0 120 60" className={'h-full flex-1 ' + color} fill="none">
          {chart === 'ring' ? (
            <>
              <circle cx="60" cy="30" r="23" strokeWidth="12" stroke="currentColor" opacity=".18" />
              <circle
                cx="60"
                cy="30"
                r="23"
                strokeWidth="12"
                stroke="currentColor"
                strokeDasharray={index === 1 ? '92 160' : '55 160'}
                transform="rotate(-90 60 30)"
              />
            </>
          ) : (
            <>
              {[10, 25, 40, 55].map((y) => (
                <path key={y} stroke="currentColor" opacity=".2" d={'M0 ' + y + 'H120'} />
              ))}
              {chart === 'bar' ? (
                series.map((height, i) => (
                  <rect
                    key={i}
                    x={i * 12}
                    y={55 - height}
                    width="8"
                    height={height}
                    fill="currentColor"
                    rx="2"
                  />
                ))
              ) : (
                <polyline
                  points={series.map((y, i) => `${i * 13},${55 - y}`).join(' ')}
                  stroke="currentColor"
                  strokeWidth="3"
                  strokeLinejoin="round"
                />
              )}
            </>
          )}
        </svg>
        <div className="grid w-1/4 gap-[2.5cqw]">
          {['w-full', 'w-4/5', 'w-full', 'w-3/4'].map((width, i) => (
            <span key={i} className={'block h-[1.7cqw] rounded-full bg-ink/15 ' + width} />
          ))}
        </div>
      </div>
    </div>
  );
}
