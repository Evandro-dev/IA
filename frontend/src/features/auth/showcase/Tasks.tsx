import {
  BookOpen,
  CalendarDays,
  CheckCheck,
  ClipboardList,
  FileText,
  FolderOpen,
  Image,
  ListChecks,
  MessageCircle,
  NotebookPen,
  Paperclip,
  Search,
} from 'lucide-react';

const tasks = [
  [FileText, Search, 'Comparar as propostas de orçamento'],
  [FolderOpen, ClipboardList, 'Organizar as etapas do projeto'],
  [BookOpen, NotebookPen, 'Resumir as notas de leitura'],
  [MessageCircle, ListChecks, 'Listar as decisões da última reunião'],
  [Image, Paperclip, 'Selecionar referências para o portfólio'],
  [CalendarDays, CheckCheck, 'Preparar o roteiro da próxima semana'],
] as const;

export function Tasks() {
  return (
    <div className="absolute inset-0 flex flex-col justify-center gap-2 px-4">
      {tasks.map(([Source, Action, title]) => (
        <div
          className="showcase-card flex h-[14%] max-h-16 items-center gap-3 rounded-[14px] border border-line bg-panel px-3 shadow-sm odd:mr-8 even:ml-8"
          key={title}
        >
          <div className="flex items-center gap-1">
            <span className="grid size-7 place-items-center rounded-lg border border-line bg-sidebar text-switch">
              <Source size={16} />
            </span>
            <span className="grid size-7 place-items-center rounded-lg border border-line bg-sidebar text-emerald-600 dark:text-emerald-400">
              <Action size={16} />
            </span>
          </div>
          <span className="text-[13px] leading-4 font-medium">{title}</span>
        </div>
      ))}
    </div>
  );
}
