/**
 * Tables with visible rows and columns (marks, transcripts): every cell is ruled, the header is
 * shaded, rows alternate, and the lines stay black when printed or saved as PDF.
 */
import { Box, Table, TableBody, TableCell, TableFooter, TableHead, TableRow } from "@mui/material";
import type { SxProps, Theme } from "@mui/material";
import type { TranscriptCourse } from "../api/types";

export const gridTableSx: SxProps<Theme> = {
  borderCollapse: "collapse",
  "& th, & td": { border: 1, borderColor: "grey.400", px: 1.25, py: 0.75 },
  "& thead th": { bgcolor: "grey.100", fontWeight: 700, whiteSpace: "nowrap" },
  "& tbody tr:nth-of-type(even)": { bgcolor: "grey.50" },
  "& tfoot td": { fontWeight: 700, color: "text.primary", fontSize: "0.875rem", bgcolor: "grey.100" },
  "@media print": {
    "& th, & td": { borderColor: "#000" },
    "& thead th, & tfoot td, & tbody tr:nth-of-type(even)": { bgcolor: "transparent" },
  },
};

/** One term of a transcript: numbered course rows, then the term's credits and GPA. */
export function TranscriptTable({ courses, gpa }: { courses: TranscriptCourse[]; gpa: string }) {
  const credits = courses.filter((c) => c.counted).reduce((sum, c) => sum + c.credits, 0);
  return (
    <Box sx={{ overflowX: "auto" }}>
      <Table size="small" sx={gridTableSx}>
        <TableHead>
          <TableRow>
            <TableCell align="center">No.</TableCell>
            <TableCell>Code</TableCell>
            <TableCell>Course title</TableCell>
            <TableCell align="center">Credits</TableCell>
            <TableCell align="center">Mark</TableCell>
            <TableCell align="center">Grade</TableCell>
            <TableCell align="center">Grade points</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {courses.map((c, i) => (
            <TableRow key={`${c.course_code}-${c.total}-${i}`} sx={c.counted ? undefined : { color: "text.secondary", "& td": { color: "text.secondary" } }}>
              <TableCell align="center">{i + 1}</TableCell>
              <TableCell sx={{ whiteSpace: "nowrap" }}>{c.course_code}</TableCell>
              <TableCell>{c.course_title}{!c.counted && " (earlier attempt, not counted)"}</TableCell>
              <TableCell align="center">{c.credits}</TableCell>
              <TableCell align="center">{c.total}</TableCell>
              <TableCell align="center"><b>{c.letter}</b></TableCell>
              <TableCell align="center">{c.points}</TableCell>
            </TableRow>
          ))}
        </TableBody>
        <TableFooter>
          <TableRow>
            <TableCell colSpan={3} align="right">Credits and GPA for the term</TableCell>
            <TableCell align="center">{credits}</TableCell>
            <TableCell colSpan={2} align="right">GPA</TableCell>
            <TableCell align="center">{gpa}</TableCell>
          </TableRow>
        </TableFooter>
      </Table>
    </Box>
  );
}
