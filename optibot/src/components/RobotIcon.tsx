interface RobotIconProps {
  className?: string;
}

export function RobotIcon({ className = "h-6 w-6" }: RobotIconProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <line
        x1="16"
        y1="4.5"
        x2="16"
        y2="8.5"
        stroke="#14B8A6"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <circle cx="16" cy="4" r="1.75" fill="#14B8A6" />
      <rect
        x="6.5"
        y="8.5"
        width="19"
        height="16.5"
        rx="5"
        fill="#F0FDFA"
        stroke="#14B8A6"
        strokeWidth="2"
      />
      <rect x="3.5" y="14.25" width="2.5" height="5.5" rx="1.25" fill="#14B8A6" />
      <rect x="26" y="14.25" width="2.5" height="5.5" rx="1.25" fill="#14B8A6" />
      <circle cx="12.5" cy="15.75" r="1.75" fill="#0F766E" />
      <circle cx="19.5" cy="15.75" r="1.75" fill="#0F766E" />
      <line
        x1="12.5"
        y1="20.5"
        x2="19.5"
        y2="20.5"
        stroke="#0F766E"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
