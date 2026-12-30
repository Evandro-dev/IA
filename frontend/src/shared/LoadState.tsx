export function LoadState({
  loading,
  error,
  reload,
}: {
  loading: boolean;
  error: string;
  reload: () => void;
}) {
  if (loading)
    return (
      <p role="status" className="my-5 text-sm text-muted">
        Carregando…
      </p>
    );
  return error ? (
    <p role="alert" className="my-5 text-sm text-danger">
      {error}{' '}
      <button className="underline" onClick={reload}>
        Tentar novamente
      </button>
    </p>
  ) : null;
}
