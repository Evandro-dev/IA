import { Component, type ReactNode } from 'react';
import { Link } from 'react-router';
import { primary } from '@shared/Dialog';

export function ScreenFailure({ returnPath }: { returnPath?: string }) {
  const verify = location.pathname === '/verify';
  return (
    <section
      role="alert"
      className="m-auto grid max-w-md justify-items-center gap-4 p-6 text-center"
    >
      <h1 className="text-xl font-semibold">Não foi possível abrir esta tela</h1>
      <p className="text-sm text-muted">
        {verify
          ? 'Verifique sua conexão e abra novamente o link recebido por e-mail.'
          : 'Verifique sua conexão. Se o aplicativo foi atualizado, recarregue a página.'}
      </p>
      {returnPath && (
        <>
          <Link className={primary} to={returnPath}>
            Voltar ao chat
          </Link>
          <p className="text-sm text-muted">
            Antes de recarregar, salve o que escreveu. Os rascunhos ficam nesta aba.
          </p>
        </>
      )}
      {verify ? (
        <a className={primary} href="/">
          Voltar ao início
        </a>
      ) : (
        <button
          type="button"
          className={returnPath ? 'text-sm underline' : primary}
          onClick={() => location.reload()}
        >
          Recarregar página
        </button>
      )}
    </section>
  );
}

// Keep the composer and any running response mounted when a lazy screen fails.
export class WorkspaceBoundary extends Component<{
  children: ReactNode;
  pathname: string;
  returnPath: string;
}> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidUpdate(previous: Readonly<typeof this.props>) {
    if (this.state.failed && previous.pathname !== this.props.pathname)
      this.setState({ failed: false });
  }
  render() {
    return this.state.failed ? (
      <ScreenFailure returnPath={this.props.returnPath} />
    ) : (
      this.props.children
    );
  }
}
