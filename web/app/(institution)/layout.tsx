import { InstitutionFrame } from "./institution/_shell";

export default function InstitutionLayout({ children }: { children: React.ReactNode }) {
  return <InstitutionFrame>{children}</InstitutionFrame>;
}
