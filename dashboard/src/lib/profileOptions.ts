import type { EducationCategory } from "@/types/dashboard"

export const EDUCATION_OPTIONS: EducationCategory[] = [
  "PASUM",
  "Diploma",
  "Undergraduate",
  "Postgraduate",
]

export const FACULTY_OPTIONS = [
  "Faculty of Built Environment",
  "Faculty of Languages and Linguistics",
  "Faculty of Pharmacy",
  "Faculty of Engineering",
  "Faculty of Education",
  "Faculty of Dentistry",
  "Faculty of Business and Economics",
  "Faculty of Medicine",
  "Faculty of Science",
  "Faculty of Computer Science & Information Technology",
  "Faculty of Arts And Social Sciences",
  "Faculty of Creative Arts",
  "Faculty of Law",
  "Faculty of Sports and Exercise Science",
] as const

export const PASUM_PROGRAMME_OPTIONS = [
  "Foundation in Social Sciences",
  "Foundation in Life Sciences",
  "Foundation in Physical Sciences",
  "Foundation for Islamic Studies in Science",
  "Special Preparatory Program to Enter Japanese Universities",
] as const

export function programmesForCategory(category: string): readonly string[] {
  if (category === "PASUM") return PASUM_PROGRAMME_OPTIONS
  if (category === "Undergraduate") return FACULTY_OPTIONS
  if (category === "all" || category === "") return [...PASUM_PROGRAMME_OPTIONS, ...FACULTY_OPTIONS]
  return []
}
