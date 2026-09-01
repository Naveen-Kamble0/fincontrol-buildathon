import { useEffect, useState } from "react";

function AnimatedCounter({
  value,
  duration = 1200,
  suffix = "",
  prefix = "",
}) {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const numericValue = Number(value) || 0;

    let startTime = null;
    let animationFrame;

    const animate = (currentTime) => {
      if (!startTime) {
        startTime = currentTime;
      }

      const progress =
        duration > 0
          ? Math.min(
              (currentTime - startTime) / duration,
              1,
            )
          : 1;

      const easedProgress =
        1 - Math.pow(1 - progress, 3);

      setCount(
        Math.floor(
          numericValue * easedProgress,
        ),
      );

      if (progress < 1) {
        animationFrame =
          requestAnimationFrame(animate);
      }
    };

    animationFrame =
      requestAnimationFrame(animate);

    return () => {
      cancelAnimationFrame(animationFrame);
    };
  }, [value, duration]);

  return (
    <span>
      {prefix}
      {count.toLocaleString()}
      {suffix}
    </span>
  );
}

export default AnimatedCounter;