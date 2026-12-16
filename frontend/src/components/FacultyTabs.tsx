/** Faculty tabs with counts, and grouping of rows by faculty (students, staff). */
import { Tab, Tabs } from "@mui/material";

export interface HasFaculty { faculty_name?: string }

const NONE = "Not in a faculty";

/** Rows grouped by faculty name, faculties in alphabetical order. */
export function byFaculty<T extends HasFaculty>(rows: T[]): [string, T[]][] {
  const groups = new Map<string, T[]>();
  for (const row of rows) {
    const name = row.faculty_name || NONE;
    groups.set(name, [...(groups.get(name) ?? []), row]);
  }
  return [...groups.entries()].sort(([a], [b]) => (a === NONE ? 1 : b === NONE ? -1 : a.localeCompare(b)));
}

export function FacultyTabs<T extends HasFaculty>({ rows, value, onChange }: {
  rows: T[]; value: string; onChange: (faculty: string) => void;
}) {
  const groups = byFaculty(rows);
  return (
    <Tabs value={value} onChange={(_, v) => onChange(v)} variant="scrollable" scrollButtons="auto" sx={{ mb: 2 }}>
      <Tab value="" label={`All faculties (${rows.length})`} />
      {groups.map(([name, items]) => <Tab key={name} value={name} label={`${name} (${items.length})`} />)}
    </Tabs>
  );
}

/** Keep only rows of ``faculty`` ("" keeps all). */
export function inFaculty<T extends HasFaculty>(rows: T[], faculty: string): T[] {
  return faculty ? rows.filter((r) => (r.faculty_name || NONE) === faculty) : rows;
}
