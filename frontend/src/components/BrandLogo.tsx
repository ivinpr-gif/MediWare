import { useId } from "react";

interface BrandLogoProps {
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
  className?: string;
}

export function BrandLogo({
  size = "sm",
  showTagline = false,
  className = "",
}: BrandLogoProps) {
  const uid = useId().replace(/:/g, "");
  const iconSize = size === "lg" ? 54 : size === "md" ? 44 : 38;
  const wordmarkClass =
    size === "lg"
      ? "text-3xl"
      : size === "md"
        ? "text-2xl"
        : "text-[21px]";
  const taglineClass =
    size === "lg"
      ? "text-[10px] tracking-[0.22em]"
      : size === "md"
        ? "text-[9px] tracking-[0.19em]"
        : "text-[8px] tracking-[0.16em]";

  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 120 120"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <defs>
          <linearGradient id={`${uid}-pin`} x1="25" y1="14" x2="88" y2="104" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#CC241C" />
            <stop offset="55%" stopColor="#B01913" />
            <stop offset="100%" stopColor="#7A0E0A" />
          </linearGradient>
          <linearGradient id={`${uid}-swoosh`} x1="16" y1="88" x2="102" y2="28" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#8E120E" />
            <stop offset="45%" stopColor="#E6B06C" />
            <stop offset="100%" stopColor="#B01913" />
          </linearGradient>
          <linearGradient id={`${uid}-check`} x1="74" y1="80" x2="100" y2="106" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#358E5A" />
            <stop offset="100%" stopColor="#2E7D4F" />
          </linearGradient>
        </defs>

        {/* Left protruding circuit traces */}
        <path
          d="M27 52H17V44"
          stroke="#8E120E"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="17" cy="42" r="3" fill="#E6B06C" stroke="#8E120E" strokeWidth="1.6" />
        <path
          d="M26 60H13"
          stroke="#B01913"
          strokeWidth="2.4"
          strokeLinecap="round"
        />
        <circle cx="11.5" cy="60" r="3" fill="#E6B06C" stroke="#B01913" strokeWidth="1.6" />

        {/* Back orbit arc (behind top-right of pin) */}
        <path
          d="M92 31C106 37 110 52 99 67"
          stroke="#E6B06C"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          d="M20 71C12 80 14 91 25 94"
          stroke="#8E120E"
          strokeWidth="2.4"
          strokeLinecap="round"
        />

        {/* Location pin body */}
        <path
          d="M60 14C39.013 14 22 30.82 22 51.56C22 73.1 45.4 95.8 56.6 105.6C58.55 107.3 61.45 107.3 63.4 105.6C74.6 95.8 98 73.1 98 51.56C98 30.82 80.987 14 60 14Z"
          fill={`url(#${uid}-pin)`}
        />

        {/* Internal subtle circuit traces */}
        <path
          d="M28 50C32 34 45 24 61 23"
          stroke="#FCE5DF"
          strokeOpacity="0.65"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <circle cx="62" cy="23" r="2.6" fill="#E6B06C" />
        <path
          d="M25 60L33 60L39 67L39 77"
          stroke="#E6B06C"
          strokeOpacity="0.85"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="39" cy="78" r="2.4" fill="#E6B06C" />
        <path
          d="M84 67L78 74L78 82"
          stroke="#FCE5DF"
          strokeOpacity="0.65"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="84.5" cy="66.5" r="2.3" fill="#E6B06C" />

        {/* Medical Cross */}
        <path
          d="M52 33C52 31.343 53.343 30 55 30H65C66.657 30 68 31.343 68 33V43H78C79.657 43 81 44.343 81 46V56C81 57.657 79.657 59 78 59H68V69C68 70.657 66.657 72 65 72H55C53.343 72 52 70.657 52 69V59H42C40.343 59 39 57.657 39 56V46C39 44.343 40.343 43 42 43H52V33Z"
          fill="#FFFFFF"
        />

        {/* Diagonal Capsule Pill inside the Cross */}
        <g transform="translate(60 51) rotate(-42)">
          <rect x="-11" y="-5" width="22" height="10" rx="5" fill="#B01913" />
          <path d="M0 -5H6C8.761 -5 11 -2.761 11 0C11 2.761 8.761 5 6 5H0V-5Z" fill="#E6B06C" />
          <line x1="0" y1="-5" x2="0" y2="5" stroke="#FFFFFF" strokeWidth="1.4" />
        </g>

        {/* Sweeping orbital swoosh around pin */}
        <path
          d="M17 81C21 97 52 96 79 73C99 56 108 38 97 29C102 36 93 52 73 68C48 88 22 90 17 81Z"
          fill={`url(#${uid}-swoosh)`}
        />

        {/* Bottom-right verified checkmark badge */}
        <circle cx="88" cy="92" r="13.5" fill="#EBEBDA" />
        <circle cx="88" cy="92" r="11" fill={`url(#${uid}-check)`} />
        <path
          d="M83.2 92.2L86.4 95.4L93 88.8"
          stroke="#FFFFFF"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>

      <span className="flex flex-col leading-none">
        <span className={`font-display font-extrabold tracking-tight ${wordmarkClass}`}>
          <span className="text-espresso">Med</span>
          <span className="relative inline-block text-espresso">
            {/* Stem of the 'i' with a crisp mini medical cross dot on top */}
            <span aria-hidden="true" className="inline-block leading-none">
              &#305;
            </span>
            <span className="sr-only">i</span>
            <svg
              aria-hidden="true"
              viewBox="0 0 10 10"
              className="absolute -top-[0.06em] left-1/2 h-[0.34em] w-[0.34em] -translate-x-1/2 text-espresso"
              fill="currentColor"
            >
              <rect x="3.8" y="0.5" width="2.4" height="9" rx="0.8" />
              <rect x="0.5" y="3.8" width="9" height="2.4" rx="0.8" />
            </svg>
          </span>
          <span className="text-primary">Ware</span>
        </span>

        {showTagline && (
          <span className={`mt-1 font-bold uppercase text-espresso-muted ${taglineClass}`}>
            FIND IT. VERIFY IT. RESERVE IT.
          </span>
        )}
      </span>
    </span>
  );
}
