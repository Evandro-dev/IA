import { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { field, icon } from '@shared/Dialog';
export function Password({
  name = 'password',
  label = 'Senha',
  fresh = false,
  focus = false,
}: {
  name?: string;
  label?: string;
  fresh?: boolean;
  focus?: boolean;
}) {
  const [show, toggle] = useState(false);
  return (
    <div className="relative">
      <label className="block text-sm">
        {label}
        <input
          name={name}
          data-initial-focus={focus}
          required
          autoComplete={fresh ? 'new-password' : 'current-password'}
          type={show ? 'text' : 'password'}
          className={field + ' mt-1 pr-12'}
        />
      </label>
      <button
        className={icon + ' absolute right-1 bottom-0'}
        type="button"
        aria-label={(show ? 'Ocultar ' : 'Mostrar ') + label.toLowerCase()}
        onClick={() => toggle(!show)}
      >
        {show ? <EyeOff size={17} /> : <Eye size={17} />}
      </button>
    </div>
  );
}
export function validateLength(password: FormDataEntryValue | undefined) {
  if (typeof password !== 'string') throw new Error('Informe a senha.');
  const length = Array.from(password.normalize('NFC')).length;
  if (length < 15 || length > 256) throw new Error('Use de 15 a 256 caracteres.');
}

export function validatePassword(
  password: FormDataEntryValue | undefined,
  confirmation: FormDataEntryValue | undefined,
) {
  if (
    typeof password !== 'string' ||
    typeof confirmation !== 'string' ||
    password.normalize('NFC') !== confirmation.normalize('NFC')
  )
    throw new Error('As senhas não coincidem.');
  validateLength(password);
}

export function NewPassword() {
  return (
    <>
      <Password label="Nova senha" fresh />
      <p className="text-xs text-muted">
        Use de 15 a 256 caracteres. Espaços fazem parte da senha.
      </p>
      <Password label="Confirmar senha" name="confirmation" fresh />
    </>
  );
}
export function Names({
  data,
  focus,
}: {
  focus?: 'name' | 'display' | 'zone';
  data?: { full_name: string; display_name: string | null; time_zone: string | null };
}) {
  return (
    <>
      <label>
        Nome completo
        <input
          data-initial-focus={focus === 'name'}
          name="full_name"
          autoComplete="name"
          className={field}
          required
          maxLength={120}
          defaultValue={data?.full_name}
        />
      </label>
      <label>
        Nome de exibição (opcional)
        <input
          data-initial-focus={focus === 'display'}
          name="display_name"
          className={field}
          autoComplete="nickname"
          maxLength={60}
          defaultValue={data?.display_name ?? ''}
        />
      </label>
      <label>
        Fuso horário
        <input
          className={field}
          required
          data-initial-focus={focus === 'zone'}
          name="time_zone"
          defaultValue={data?.time_zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone}
          list="zones"
        />
      </label>
      <datalist id="zones">
        {['UTC', ...Intl.supportedValuesOf('timeZone')].map((z) => (
          <option value={z} key={z} />
        ))}
      </datalist>
    </>
  );
}
