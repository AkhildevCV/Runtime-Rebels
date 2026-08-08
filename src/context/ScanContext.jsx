import { createContext, useContext, useEffect, useState } from "react";

const ScanContext = createContext();

const pipeline = [
  "Scan",
  "SBOM",
  "Analyze",
  "CVE",
  "Reachability",
  "Patch",
  "QA",
  "PR",
];

export function ScanProvider({ children }) {
  const [currentStep, setCurrentStep] = useState(-1);

  const [stats, setStats] = useState({
    riskScore: 78,
    repositories: 12,
    critical: 4,
    reachable: 2,
    fixed: 11,
    pr: 1,
  });

  const [activity, setActivity] = useState([
    {
      title: "Waiting for scan...",
      time: "Now",
    },
  ]);

  const startScan = () => {
    setCurrentStep(0);

    setActivity([
      {
        title: "Repository scan started",
        time: "Now",
      },
    ]);
  };

  useEffect(() => {
    if (currentStep >= pipeline.length) return;

    const timer = setTimeout(() => {
      if (currentStep > 0) {
        setActivity((prev) => [
          {
            title: `${pipeline[currentStep - 1]} completed`,
            time: "Just now",
          },
          ...prev,
        ]);
      }

      switch (currentStep) {
        case 3:
          setStats((s) => ({
            ...s,
            critical: 6,
          }));
          break;

        case 5:
          setStats((s) => ({
            ...s,
            fixed: s.fixed + 1,
          }));
          break;

        case 7:
          setStats((s) => ({
            ...s,
            pr: s.pr + 1,
            riskScore: 91,
          }));
          break;

        default:
          break;
      }

      setCurrentStep((s) => s + 1);
    }, 1800);

    return () => clearTimeout(timer);
  }, [currentStep]);

  useEffect(() => {
  startScan();
}, []);

  return (
    <ScanContext.Provider
      value={{
        currentStep,
        pipeline,
        stats,
        activity,
        startScan,
      }}
    >
      {children}
    </ScanContext.Provider>
  );
}

export function useScan() {
  return useContext(ScanContext);
}