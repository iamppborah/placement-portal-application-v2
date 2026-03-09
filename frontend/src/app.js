const { createApp } = Vue;

createApp({
  delimiters: ["[[", "]]"],
  data() {
    return {
      appName: "Placement Portal Application V2",
      view: "login",
      currentUser: null,
      flash: {
        message: "",
        typeClass: "alert-info",
      },
      loginForm: {
        role: "admin",
        email: "",
        password: "",
      },
      studentForm: {
        full_name: "",
        student_identifier: "",
        email: "",
        phone: "",
        department: "",
        program: "",
        graduation_year: "",
        cgpa: "",
        skills: "",
        experience_summary: "",
        password: "",
      },
      companyForm: {
        company_name: "",
        email: "",
        phone: "",
        industry: "",
        location: "",
        website: "",
        hr_contact_name: "",
        hr_contact_email: "",
        hr_contact_phone: "",
        about_company: "",
        password: "",
      },
      companyDriveForm: {
        title: "",
        job_description: "",
        eligibility_criteria: "",
        skills_required: "",
        experience_required: "",
        salary_package: "",
        benefits: "",
        location: "",
        application_deadline: "",
      },
      adminState: {
        counts: {
          students: 0,
          companies: 0,
          applications: 0,
          placement_drives: 0,
        },
        filters: {
          student_q: "",
          company_q: "",
        },
        pending_companies: [],
        students: [],
        companies: [],
        drives: [],
        applications: [],
        placements: [],
        notifications: [],
        reports: [],
      },
      adminFilters: {
        student_q: "",
        company_q: "",
      },
      companyState: {
        summary: {
          drive_count: 0,
          applicant_count: 0,
          shortlisted_candidate_count: 0,
        },
        drives: [],
        applications: [],
        placements: [],
        notifications: [],
        exports: [],
      },
      companyApplicationForms: {},
      companyInterviewForms: {},
      companyPlacementForms: {},
      studentProfileForm: {
        full_name: "",
        phone: "",
        department: "",
        program: "",
        graduation_year: "",
        cgpa: "",
        skills: "",
        resume_filename: "",
        experience_summary: "",
      },
      studentState: {
        summary: {
          available_drive_count: 0,
          application_count: 0,
          offer_count: 0,
        },
        filters: {
          company_q: "",
          title_q: "",
          skill_q: "",
        },
        available_drives: [],
        applications: [],
        placements: [],
        notifications: [],
        exports: [],
      },
      studentFilters: {
        company_q: "",
        title_q: "",
        skill_q: "",
      },
    };
  },
  computed: {
    adminCards() {
      return [
        { label: "Students", value: this.adminState.counts.students },
        { label: "Companies", value: this.adminState.counts.companies },
        { label: "Applications", value: this.adminState.counts.applications },
        { label: "Placement Drives", value: this.adminState.counts.placement_drives },
      ];
    },
    companyCards() {
      return [
        { label: "Job Postings", value: this.companyState.summary.drive_count },
        { label: "Applicants", value: this.companyState.summary.applicant_count },
        { label: "Shortlisted Pipeline", value: this.companyState.summary.shortlisted_candidate_count },
        { label: "Placements", value: this.companyState.placements.length },
      ];
    },
    studentCards() {
      return [
        { label: "Available Jobs", value: this.studentState.summary.available_drive_count },
        { label: "Applications", value: this.studentState.summary.application_count },
        { label: "Offers", value: this.studentState.summary.offer_count },
        { label: "Placements", value: this.studentState.placements.length },
      ];
    },
  },
  methods: {
    async api(path, options = {}) {
      const response = await fetch(path, {
        headers: {
          "Content-Type": "application/json",
          ...(options.headers || {}),
        },
        credentials: "same-origin",
        ...options,
      });

      let payload = null;
      const contentType = response.headers.get("content-type") || "";
      if (contentType.includes("application/json")) {
        payload = await response.json();
      }

      if (!response.ok) {
        const message = payload?.error || "Request failed.";
        const error = new Error(message);
        error.payload = payload;
        throw error;
      }

      return payload;
    },
    setFlash(message, type = "info") {
      this.flash.message = message;
      this.flash.typeClass = `alert-${type}`;
    },
    clearFlash() {
      this.flash.message = "";
      this.flash.typeClass = "alert-info";
    },
    goTo(view) {
      this.clearFlash();
      this.view = view;
      window.location.hash = view;
    },
    syncViewFromHash() {
      const target = window.location.hash.replace("#", "").trim();
      if (target) {
        this.view = target;
      }
    },
    async loadCurrentUser() {
      const payload = await this.api("/api/auth/me", { method: "GET", headers: {} });
      if (!payload.authenticated) {
        this.currentUser = null;
        if (["admin", "company", "student"].includes(this.view)) {
          this.goTo("login");
        }
        return;
      }

      this.currentUser = payload.user;
      await this.routeToDashboard(payload.user.role);
    },
    async routeToDashboard(role) {
      if (role === "admin") {
        await this.loadAdminDashboard();
        this.goTo("admin");
      } else if (role === "company") {
        await this.loadCompanyDashboard();
        this.goTo("company");
      } else if (role === "student") {
        await this.loadStudentDashboard();
        this.goTo("student");
      }
    },
    async login() {
      this.clearFlash();
      try {
        const payload = await this.api("/api/auth/login", {
          method: "POST",
          body: JSON.stringify(this.loginForm),
        });
        this.currentUser = payload.user;
        this.setFlash("Login successful.", "success");
        await this.routeToDashboard(payload.user.role);
      } catch (error) {
        if (error.payload?.code === "company_pending") {
          this.currentUser = null;
          this.setFlash("Company account is pending admin approval.", "warning");
          this.goTo("company-pending");
          return;
        }

        if (error.payload?.code === "company_rejected") {
          this.currentUser = null;
          this.setFlash("Company registration was rejected.", "danger");
          this.goTo("company-rejected");
          return;
        }

        this.setFlash(error.message, "danger");
      }
    },
    async logout() {
      await this.api("/api/auth/logout", { method: "POST" });
      this.currentUser = null;
      this.setFlash("Logged out successfully.", "success");
      this.goTo("login");
    },
    async registerStudent() {
      this.clearFlash();
      try {
        const payload = await this.api("/api/auth/register/student", {
          method: "POST",
          body: JSON.stringify(this.studentForm),
        });
        this.setFlash(payload.message, "success");
        this.loginForm.role = "student";
        this.loginForm.email = this.studentForm.email;
        this.loginForm.password = this.studentForm.password;
        this.goTo("login");
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async registerCompany() {
      this.clearFlash();
      try {
        const payload = await this.api("/api/auth/register/company", {
          method: "POST",
          body: JSON.stringify(this.companyForm),
        });
        this.setFlash(payload.message, "success");
        this.loginForm.role = "company";
        this.loginForm.email = this.companyForm.email;
        this.loginForm.password = this.companyForm.password;
        this.goTo("company-pending");
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async loadAdminDashboard() {
      const params = new URLSearchParams();
      if (this.adminFilters.student_q.trim()) {
        params.set("student_q", this.adminFilters.student_q.trim());
      }
      if (this.adminFilters.company_q.trim()) {
        params.set("company_q", this.adminFilters.company_q.trim());
      }

      const query = params.toString();
      const payload = await this.api(`/api/admin/dashboard${query ? `?${query}` : ""}`, {
        method: "GET",
        headers: {},
      });
      this.adminState = payload;
      this.adminFilters = { ...payload.filters };
    },
    async loadCompanyDashboard() {
      const payload = await this.api("/api/company/dashboard", { method: "GET", headers: {} });
      this.companyState = payload;
      this.currentUser = payload.user;
      this.initializeCompanyForms(payload.applications || []);
    },
    async loadStudentDashboard() {
      const params = new URLSearchParams();
      if (this.studentFilters.company_q.trim()) {
        params.set("company_q", this.studentFilters.company_q.trim());
      }
      if (this.studentFilters.title_q.trim()) {
        params.set("title_q", this.studentFilters.title_q.trim());
      }
      if (this.studentFilters.skill_q.trim()) {
        params.set("skill_q", this.studentFilters.skill_q.trim());
      }

      const query = params.toString();
      const payload = await this.api(`/api/student/dashboard${query ? `?${query}` : ""}`, {
        method: "GET",
        headers: {},
      });
      this.studentState = payload;
      this.currentUser = payload.user;
      this.studentFilters = { ...payload.filters };
      this.initializeStudentProfileForm(payload.user);
    },
    async updateCompanyApproval(userId, action) {
      try {
        const payload = await this.api(`/api/admin/companies/${userId}/approval`, {
          method: "POST",
          body: JSON.stringify({ action }),
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async updateUserAccountStatus(userId, action) {
      try {
        const payload = await this.api(`/api/admin/users/${userId}/account-status`, {
          method: "POST",
          body: JSON.stringify({ action }),
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async updateDriveStatus(driveId, action) {
      try {
        const payload = await this.api(`/api/admin/drives/${driveId}/status`, {
          method: "POST",
          body: JSON.stringify({ action }),
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async removeCompany(userId) {
      if (!window.confirm("Remove this company profile?")) {
        return;
      }

      try {
        const payload = await this.api(`/api/admin/companies/${userId}`, {
          method: "DELETE",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async removeStudent(userId) {
      if (!window.confirm("Remove this student profile?")) {
        return;
      }

      try {
        const payload = await this.api(`/api/admin/students/${userId}`, {
          method: "DELETE",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async removeDrive(driveId) {
      if (!window.confirm("Remove this placement drive?")) {
        return;
      }

      try {
        const payload = await this.api(`/api/admin/drives/${driveId}`, {
          method: "DELETE",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async removeApplication(applicationId) {
      if (!window.confirm("Remove this application record?")) {
        return;
      }

      try {
        const payload = await this.api(`/api/admin/applications/${applicationId}`, {
          method: "DELETE",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async resetAdminFilters() {
      this.adminFilters = {
        student_q: "",
        company_q: "",
      };
      await this.loadAdminDashboard();
    },
    async runDailyReminderJob() {
      try {
        const payload = await this.api("/api/admin/jobs/run-daily-reminders", {
          method: "POST",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async runMonthlyReportJob() {
      try {
        const payload = await this.api("/api/admin/jobs/run-monthly-report", {
          method: "POST",
        });
        this.setFlash(payload.message, "success");
        await this.loadAdminDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    resetCompanyDriveForm() {
      this.companyDriveForm = {
        title: "",
        job_description: "",
        eligibility_criteria: "",
        skills_required: "",
        experience_required: "",
        salary_package: "",
        benefits: "",
        location: "",
        application_deadline: "",
      };
    },
    initializeCompanyForms(applications) {
      this.companyApplicationForms = {};
      this.companyInterviewForms = {};
      this.companyPlacementForms = {};

      applications.forEach((application) => {
        this.companyApplicationForms[application.id] = {
          feedback: application.feedback || "",
        };
        this.companyInterviewForms[application.id] = {
          scheduled_for: this.dateTimeLocalValue(application.interview_schedule?.scheduled_for),
          mode: application.interview_schedule?.mode || "",
          meeting_link: application.interview_schedule?.meeting_link || "",
          interviewer_name: application.interview_schedule?.interviewer_name || "",
          notes: application.interview_schedule?.notes || "",
        };
        this.companyPlacementForms[application.id] = {
          joining_date: application.placement?.joining_date || "",
        };
      });
    },
    dateTimeLocalValue(isoString) {
      if (!isoString) {
        return "";
      }
      return String(isoString).slice(0, 16);
    },
    async createDrive() {
      this.clearFlash();
      try {
        const payload = await this.api("/api/company/drives", {
          method: "POST",
          body: JSON.stringify(this.companyDriveForm),
        });
        this.setFlash(payload.message, "success");
        this.resetCompanyDriveForm();
        await this.loadCompanyDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async updateCompanyOwnedDriveStatus(driveId, action) {
      try {
        const payload = await this.api(`/api/company/drives/${driveId}/status`, {
          method: "POST",
          body: JSON.stringify({ action }),
        });
        this.setFlash(payload.message, "success");
        await this.loadCompanyDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async updateCompanyApplicationStatus(applicationId, action) {
      try {
        const payload = await this.api(`/api/company/applications/${applicationId}/status`, {
          method: "POST",
          body: JSON.stringify({
            action,
            feedback: this.companyApplicationForms[applicationId]?.feedback || "",
            joining_date: this.companyPlacementForms[applicationId]?.joining_date || "",
          }),
        });
        this.setFlash(payload.message, "success");
        await this.loadCompanyDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async scheduleCompanyInterview(applicationId) {
      try {
        const payload = await this.api(`/api/company/applications/${applicationId}/interview-schedule`, {
          method: "POST",
          body: JSON.stringify(this.companyInterviewForms[applicationId] || {}),
        });
        this.setFlash(payload.message, "success");
        await this.loadCompanyDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async triggerCompanyExport() {
      try {
        const payload = await this.api("/api/company/exports/history", {
          method: "POST",
        });
        this.setFlash(payload.message, "success");
        await this.loadCompanyDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    initializeStudentProfileForm(user) {
      const profile = user?.student_profile || {};
      this.studentProfileForm = {
        full_name: user?.full_name || "",
        phone: user?.phone || "",
        department: profile.department || "",
        program: profile.program || "",
        graduation_year: profile.graduation_year ? String(profile.graduation_year) : "",
        cgpa: profile.cgpa !== null && profile.cgpa !== undefined ? String(profile.cgpa) : "",
        skills: profile.skills || "",
        resume_filename: profile.resume_filename || "",
        experience_summary: profile.experience_summary || "",
      };
    },
    async updateStudentProfile() {
      try {
        const payload = await this.api("/api/student/profile", {
          method: "POST",
          body: JSON.stringify(this.studentProfileForm),
        });
        this.setFlash(payload.message, "success");
        await this.loadStudentDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async applyToDrive(driveId) {
      try {
        const payload = await this.api("/api/student/applications", {
          method: "POST",
          body: JSON.stringify({ drive_id: driveId }),
        });
        this.setFlash(payload.message, "success");
        await this.loadStudentDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
    async resetStudentFilters() {
      this.studentFilters = {
        company_q: "",
        title_q: "",
        skill_q: "",
      };
      await this.loadStudentDashboard();
    },
    async triggerStudentExport() {
      try {
        const payload = await this.api("/api/student/exports/applications", {
          method: "POST",
        });
        this.setFlash(payload.message, "success");
        await this.loadStudentDashboard();
      } catch (error) {
        this.setFlash(error.message, "danger");
      }
    },
  },
  async mounted() {
    this.syncViewFromHash();
    window.addEventListener("hashchange", this.syncViewFromHash);
    try {
      await this.loadCurrentUser();
    } catch (_error) {
      this.currentUser = null;
    }
  },
}).mount("#app");
