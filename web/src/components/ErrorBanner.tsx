interface Props {
  message: string;
}

export function ErrorBanner({ message }: Props) {
  return (
    <div role="alert" className="error-banner">
      {message}
    </div>
  );
}
