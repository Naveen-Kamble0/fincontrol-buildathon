function LoadingScreen({ message = "Loading FinControl AI..." }) {
  return (
    <div className="loading-screen">
      <div className="loading-content">
        <div className="loading-logo">
          FN
        </div>

        <div className="loading-spinner" />

        <h2>FinControl AI</h2>

        <p>{message}</p>
      </div>
    </div>
  );
}

export default LoadingScreen;