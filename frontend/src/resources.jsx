import api, { errorMessage } from "./api.js";

export const ROLES = { ADMIN: "ADMIN", HOD: "HOD", FACULTY: "FACULTY", STUDENT: "STUDENT" };
const { ADMIN, HOD, FACULTY, STUDENT } = ROLES;
const ALL = [ADMIN, HOD, FACULTY, STUDENT];
const STAFF = [ADMIN, HOD, FACULTY];
const MANAGERS = [ADMIN, HOD];

const GENDER = [{ value: "M", label: "Male" }, { value: "F", label: "Female" }, { value: "O", label: "Other" }];
const INDEXING = [
  { value: "SCOPUS", label: "Scopus" }, { value: "SCI", label: "SCI / SCIE" }, { value: "WOS", label: "Web of Science" },
  { value: "UGC", label: "UGC CARE" }, { value: "OTHER", label: "Other" },
];
const ENGAGEMENT = [
  { value: "INVIGILATION", label: "Invigilation" }, { value: "EVALUATION", label: "Paper evaluation" },
  { value: "CONFERENCE", label: "Conference" }, { value: "WORKSHOP", label: "Workshop / FDP" },
  { value: "GUEST_LECTURE", label: "Guest lecture" }, { value: "OTHER", label: "Other" },
];
const LEAVE_TYPES = [
  { value: "CASUAL", label: "Casual" }, { value: "SICK", label: "Sick" }, { value: "ACADEMIC", label: "Academic / conference" },
  { value: "EARNED", label: "Earned" }, { value: "OTHER", label: "Other" },
];
const ROLE_OPTIONS = [{ value: "FACULTY", label: "Faculty" }, { value: "HOD", label: "Head of department" }];
const YEARS = [1, 2, 3, 4, 5, 6].map((y) => ({ value: y, label: `Year ${y}` }));
const RATINGS = [5, 4, 3, 2, 1].map((r) => ({ value: r, label: `${r} - ${["", "Poor", "Fair", "Good", "Very good", "Excellent"][r]}` }));

const label = (options, value) => options.find((o) => String(o.value) === String(value))?.label ?? value;
const choice = (key, name, options) => ({ key, label: name, render: (row) => label(options, row[key]) });
const col = (key, name, extra = {}) => ({ key, label: name, ...extra });
const badge = (row) => <span className={`badge badge-${row.status.toLowerCase()}`}>{row.status.charAt(0) + row.status.slice(1).toLowerCase()}</span>;

const from = {
  department: { endpoint: "/departments/", label: (d) => `${d.name} (${d.code})` },
  faculty: { endpoint: "/faculty/", label: (f) => f.full_name },
  course: { endpoint: "/courses/", label: (c) => `${c.code} - ${c.name}` },
};

// Records that belong to a faculty member: anyone on staff may add; edit/delete rules are re-checked by the API.
const ownedCan = {
  create: STAFF,
  edit: (u, row) => u.role === ADMIN || u.role === HOD || row.faculty === u.faculty_id,
  remove: (u, row) => u.role === ADMIN || u.role === HOD || row.faculty === u.faculty_id,
};
const facultyPicker = { name: "faculty", label: "Faculty member", type: "select", optionsFrom: from.faculty, required: true, hideFor: [FACULTY] };

export const RESOURCES = [
  {
    key: "faculty", path: "/faculty", group: "People", title: "Faculty", endpoint: "/faculty/", roles: ALL,
    intro: "Profiles, qualifications and teaching subjects.",
    columns: [
      col("full_name", "Name"), col("department_name", "Department"), col("designation", "Designation"),
      col("qualification", "Qualification"), col("experience_years", "Experience (yrs)"), col("email", "Email"),
    ],
    fields: [
      { name: "first_name", label: "First name", required: true },
      { name: "last_name", label: "Last name" },
      { name: "username", label: "Username", required: true, adminOnly: true, createOnly: true },
      { name: "email", label: "Email", type: "email", required: true },
      { name: "password", label: "Password", type: "password", required: true, adminOnly: true, createOnly: true, help: "At least 10 characters. Not a common password." },
      { name: "role", label: "Role", type: "select", options: ROLE_OPTIONS, adminOnly: true, defaultValue: "FACULTY" },
      { name: "department", label: "Department", type: "select", optionsFrom: from.department, required: true, adminOnly: true },
      { name: "designation", label: "Designation", adminOnly: true },
      { name: "gender", label: "Gender", type: "select", options: GENDER },
      { name: "phone", label: "Phone" },
      { name: "qualification", label: "Qualification" },
      { name: "experience_years", label: "Years of experience", type: "number" },
      { name: "teaching_subjects", label: "Teaching subjects" },
    ],
    can: { create: [ADMIN], edit: (u, row) => u.role === ADMIN || row.user_id === u.id, remove: [ADMIN] },
  },
  {
    key: "students", path: "/students", group: "People", title: "Students", endpoint: "/students/", roles: ALL,
    intro: "Student accounts and the department and year they belong to.",
    columns: [
      col("full_name", "Name"), col("department_name", "Department"), col("programme", "Programme"),
      col("year", "Year"), col("email", "Email"),
    ],
    fields: [
      { name: "first_name", label: "First name", required: true },
      { name: "last_name", label: "Last name" },
      { name: "username", label: "Username", required: true, createOnly: true },
      { name: "email", label: "Email", type: "email", required: true },
      { name: "password", label: "Password", type: "password", required: true, createOnly: true, help: "At least 10 characters. Not a common password." },
      { name: "department", label: "Department", type: "select", optionsFrom: from.department, required: true },
      { name: "programme", label: "Programme", placeholder: "B.Tech" },
      { name: "year", label: "Year", type: "select", options: YEARS, required: true, defaultValue: 1 },
      { name: "gender", label: "Gender", type: "select", options: GENDER },
      { name: "phone", label: "Phone" },
    ],
    can: { create: [ADMIN], edit: [ADMIN], remove: [ADMIN] },
  },
  {
    key: "departments", path: "/departments", group: "People", title: "Departments", endpoint: "/departments/", roles: MANAGERS,
    columns: [col("name", "Name"), col("code", "Code")],
    fields: [{ name: "name", label: "Name", required: true }, { name: "code", label: "Code", required: true }],
    can: { create: [ADMIN], edit: [ADMIN], remove: [ADMIN] },
  },
  {
    key: "courses", path: "/courses", group: "Teaching", title: "Courses", endpoint: "/courses/", roles: ALL,
    columns: [col("code", "Code"), col("name", "Course"), col("department_name", "Department"), col("year", "Year")],
    fields: [
      { name: "code", label: "Course code", required: true },
      { name: "name", label: "Course name", required: true },
      { name: "department", label: "Department", type: "select", optionsFrom: from.department, required: true },
      { name: "year", label: "Year", type: "select", options: YEARS, required: true, defaultValue: 1 },
    ],
    can: { create: MANAGERS, edit: MANAGERS, remove: MANAGERS },
  },
  {
    key: "allocations", path: "/allocations", group: "Teaching", title: "Course allocation", endpoint: "/allocations/", roles: STAFF,
    intro: "Who teaches which course each term. Faculty and course must share a department.",
    columns: [col("faculty_name", "Faculty"), col("course_label", "Course"), col("academic_term", "Term")],
    fields: [
      { name: "faculty", label: "Faculty member", type: "select", optionsFrom: from.faculty, required: true },
      { name: "course", label: "Course", type: "select", optionsFrom: from.course, required: true },
      { name: "academic_term", label: "Academic term", required: true, placeholder: "2026-27 Semester 1" },
    ],
    can: { create: MANAGERS, edit: MANAGERS, remove: MANAGERS },
  },
  {
    key: "schedules", path: "/schedules", group: "Teaching", title: "Schedules", endpoint: "/schedules/", roles: ALL,
    intro: "Lectures are checked for clashes: a lecturer or room can't be double-booked.",
    columns: [
      col("start", "Starts", { format: "datetime" }), col("end", "Ends", { format: "datetime" }),
      col("course_label", "Course"), col("faculty_name", "Faculty"), col("room", "Room"), col("topic", "Topic"),
    ],
    fields: [
      facultyPicker,
      { name: "course", label: "Course", type: "select", optionsFrom: from.course, required: true },
      { name: "room", label: "Room", required: true },
      { name: "topic", label: "Topic covered" },
      { name: "start", label: "Starts", type: "datetime-local", required: true },
      { name: "end", label: "Ends", type: "datetime-local", required: true },
    ],
    can: ownedCan,
  },
  {
    key: "marksheets", path: "/marksheets", group: "Teaching", title: "Results", endpoint: "/marksheets/", roles: ALL, download: true,
    intro: "Mark sheets. Students see results for their own department and year.",
    columns: [
      col("course_label", "Course"), col("description", "Description"), col("faculty_name", "Uploaded by"),
      col("original_filename", "File"), col("uploaded_at", "Uploaded", { format: "datetime" }),
    ],
    fields: [
      facultyPicker,
      { name: "course", label: "Course", type: "select", optionsFrom: from.course, required: true },
      { name: "description", label: "Description", placeholder: "First-year results announced" },
      { name: "file", label: "Mark sheet", type: "file", required: true, accept: ".pdf,.csv,.xls,.xlsx,.doc,.docx", help: "PDF, CSV, Excel or Word. Up to 10 MB." },
    ],
    can: ownedCan,
  },
  {
    key: "feedback", path: "/feedback", group: "Teaching", title: "Feedback", endpoint: "/feedback/", roles: ALL,
    intro: "Students rate teaching once per faculty member and course.",
    columns: [
      col("faculty_name", "Faculty"), col("course_label", "Course"), col("rating", "Rating"),
      col("comment", "Comment"), col("created_at", "Submitted", { format: "datetime" }),
    ],
    fields: [
      { name: "faculty", label: "Faculty member", type: "select", optionsFrom: from.faculty, required: true },
      { name: "course", label: "Course", type: "select", optionsFrom: from.course, required: true },
      { name: "rating", label: "Rating", type: "select", options: RATINGS, required: true },
      { name: "comment", label: "Comment", type: "textarea" },
    ],
    can: { create: [STUDENT] },
  },
  {
    key: "publications", path: "/publications", group: "Faculty work", title: "Publications", endpoint: "/publications/", roles: ALL, download: true,
    columns: [
      col("title", "Title"), col("faculty_name", "Faculty"), col("journal_name", "Journal"),
      choice("indexing", "Indexing", INDEXING), col("publish_date", "Published", { format: "date" }),
    ],
    fields: [
      facultyPicker,
      { name: "title", label: "Paper title", required: true },
      { name: "authors", label: "Authors", required: true, placeholder: "Comma-separated" },
      { name: "journal_name", label: "Journal", required: true },
      { name: "issue_no", label: "Volume / issue" },
      { name: "total_pages", label: "Total pages", type: "number" },
      { name: "publisher_name", label: "Publisher" },
      { name: "publish_date", label: "Publication date", type: "date", required: true },
      { name: "indexing", label: "Indexing", type: "select", options: INDEXING, defaultValue: "OTHER" },
      { name: "doi", label: "DOI" },
      { name: "url", label: "Article URL", type: "url" },
      { name: "file", label: "Paper (optional)", type: "file", accept: ".pdf,.doc,.docx", help: "PDF or Word. Up to 10 MB." },
    ],
    can: ownedCan,
  },
  {
    key: "engagements", path: "/engagements", group: "Faculty work", title: "Engagements", endpoint: "/engagements/", roles: ALL,
    intro: "Invigilation, evaluation, conferences and other duties outside the classroom.",
    columns: [
      col("faculty_name", "Faculty"), col("description", "Description"), choice("engagement_type", "Type", ENGAGEMENT),
      col("from_date", "From", { format: "date" }), col("to_date", "To", { format: "date" }), col("venue", "Venue"), col("place", "Place"),
    ],
    fields: [
      facultyPicker,
      { name: "description", label: "Description", required: true },
      { name: "engagement_type", label: "Type", type: "select", options: ENGAGEMENT, defaultValue: "OTHER" },
      { name: "from_date", label: "From", type: "date", required: true },
      { name: "to_date", label: "To", type: "date", required: true },
      { name: "venue", label: "Venue" },
      { name: "place", label: "City / town" },
      { name: "state", label: "State" },
    ],
    can: ownedCan,
  },
  {
    key: "leaves", path: "/leaves", group: "Faculty work", title: "Leave requests", endpoint: "/leaves/", roles: STAFF,
    intro: "Heads of department review their own department. Admins review heads of department.",
    columns: [
      col("faculty_name", "Faculty"), choice("leave_type", "Type", LEAVE_TYPES),
      col("start_date", "From", { format: "date" }), col("end_date", "To", { format: "date" }),
      col("reason", "Reason"), { key: "status", label: "Status", render: badge }, col("review_note", "Reviewer's note"),
    ],
    fields: [
      { name: "leave_type", label: "Leave type", type: "select", options: LEAVE_TYPES, required: true, defaultValue: "CASUAL" },
      { name: "start_date", label: "From", type: "date", required: true },
      { name: "end_date", label: "To", type: "date", required: true },
      { name: "reason", label: "Reason", type: "textarea", required: true },
    ],
    createLabel: "Request leave",
    can: {
      create: [FACULTY, HOD],
      remove: (u, row) => row.status === "PENDING" && row.faculty === u.faculty_id && [FACULTY, HOD].includes(u.role),
    },
    removeLabel: "Withdraw",
    rowActions: ["approve", "reject"].map((verb) => ({
      label: verb === "approve" ? "Approve" : "Reject",
      show: (u, row) => MANAGERS.includes(u.role) && row.status === "PENDING" && row.faculty !== u.faculty_id,
      run: async (row) => {
        const note = window.prompt(`Add a note for ${row.faculty_name} (optional)`, "");
        if (note === null) return;
        try {
          await api.post(`/leaves/${row.id}/${verb}/`, { note });
        } catch (e) {
          window.alert(errorMessage(e));
        }
      },
    })),
  },
];
