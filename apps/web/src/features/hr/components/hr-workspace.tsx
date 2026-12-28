"use client";

import { useState, type FormEvent } from "react";
import { CalendarDays, Plus, Trash2, UserCog, Users, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import {
  useCreateEmployee,
  useCreateLeave,
  useDecideLeave,
  useDeleteEmployee,
  useEmployees,
  useHrSummary,
  useLeave,
} from "@/features/hr/hooks";
import { cn } from "@/lib/utils/cn";

const EMPLOYEE_TYPES = ["full_time", "part_time", "contract", "intern", "volunteer"];
const EMPLOYEE_STATUSES = ["active", "probation", "on_leave", "suspended", "terminated"];
const LEAVE_TYPES = ["annual", "sick", "unpaid", "maternity", "paternity", "other"];

const emptyEmployee = {
  first_name: "",
  last_name: "",
  email: "",
  phone: "",
  department: "",
  position: "",
  employment_type: "full_time",
  status: "active",
  hire_date: "",
  contract_end_date: "",
  salary: "",
  currency: "USD",
};

export function HrWorkspace() {
  const [tab, setTab] = useState<"employees" | "leave">("employees");
  const [showEmployeeForm, setShowEmployeeForm] = useState(false);
  const [showLeaveForm, setShowLeaveForm] = useState(false);
  const [employeeForm, setEmployeeForm] = useState(emptyEmployee);
  const [leaveForm, setLeaveForm] = useState({
    employee_id: "",
    leave_type: "annual",
    start_date: "",
    end_date: "",
    reason: "",
  });
  const [statusFilter, setStatusFilter] = useState("");

  const summary = useHrSummary();
  const employees = useEmployees(statusFilter ? { status: statusFilter } : undefined);
  const leave = useLeave();
  const createEmployee = useCreateEmployee();
  const deleteEmployee = useDeleteEmployee();
  const createLeave = useCreateLeave();
  const decideLeave = useDecideLeave();

  function submitEmployee(event: FormEvent) {
    event.preventDefault();
    const payload: Record<string, unknown> = {
      ...employeeForm,
      salary: employeeForm.salary ? employeeForm.salary : null,
      hire_date: employeeForm.hire_date || null,
      contract_end_date: employeeForm.contract_end_date || null,
    };
    createEmployee.mutate(payload, {
      onSuccess: () => {
        setEmployeeForm(emptyEmployee);
        setShowEmployeeForm(false);
      },
    });
  }

  function submitLeave(event: FormEvent) {
    event.preventDefault();
    createLeave.mutate(leaveForm, {
      onSuccess: () => {
        setLeaveForm({
          employee_id: "",
          leave_type: "annual",
          start_date: "",
          end_date: "",
          reason: "",
        });
        setShowLeaveForm(false);
      },
    });
  }

  if (summary.isError) {
    return (
      <div>
        <PageHeader title="Human Resources" description="People, leave, and compliance." />
        <ErrorState message="Could not load HR data. Check your organization permissions." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Human Resources"
        description="Employee records, contracts, and leave decisions — connected to your AI workforce and approvals."
        actions={
          <Button
            onClick={() => {
              if (tab === "employees") setShowEmployeeForm((value) => !value);
              else setShowLeaveForm((value) => !value);
            }}
          >
            {tab === "employees" ? (
              <Plus className="mr-1.5 h-4 w-4" />
            ) : (
              <CalendarDays className="mr-1.5 h-4 w-4" />
            )}
            {tab === "employees" ? "Add employee" : "Request leave"}
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Employees"
              value={summary.data?.employees ?? 0}
              hint={`${summary.data?.active_employees ?? 0} active`}
              icon={Users}
            />
            <KpiCard
              label="Departments"
              value={summary.data?.departments.length ?? 0}
              hint={summary.data?.departments.slice(0, 3).join(", ") || "No departments yet"}
              icon={UserCog}
            />
            <KpiCard
              label="Pending leave"
              value={summary.data?.pending_leave ?? 0}
              hint={`${summary.data?.approved_leave ?? 0} approved`}
              tone={(summary.data?.pending_leave ?? 0) > 0 ? "warning" : "default"}
              icon={CalendarDays}
            />
            <KpiCard
              label="Contracts expiring (60d)"
              value={summary.data?.contracts_expiring_60d ?? 0}
              tone={(summary.data?.contracts_expiring_60d ?? 0) > 0 ? "warning" : "default"}
              icon={CalendarDays}
            />
          </>
        )}
      </div>

      <div className="border-border bg-card flex gap-1 rounded-xl border p-1.5">
        {(["employees", "leave"] as const).map((item) => (
          <button
            key={item}
            type="button"
            onClick={() => setTab(item)}
            className={cn(
              "rounded-lg px-4 py-1.5 text-sm font-medium transition-colors",
              tab === item
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted",
            )}
          >
            {item === "employees" ? "Employees" : "Leave requests"}
          </button>
        ))}
      </div>

      {tab === "employees" ? (
        <>
          {showEmployeeForm ? (
            <form
              onSubmit={submitEmployee}
              className="border-border bg-card space-y-4 rounded-xl border p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold">Add employee</h2>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowEmployeeForm(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>First name *</Label>
                  <Input
                    required
                    value={employeeForm.first_name}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, first_name: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Last name</Label>
                  <Input
                    value={employeeForm.last_name}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, last_name: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Email</Label>
                  <Input
                    type="email"
                    value={employeeForm.email}
                    onChange={(e) => setEmployeeForm({ ...employeeForm, email: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Department</Label>
                  <Input
                    placeholder="Finance"
                    value={employeeForm.department}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, department: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Position</Label>
                  <Input
                    placeholder="Accountant"
                    value={employeeForm.position}
                    onChange={(e) => setEmployeeForm({ ...employeeForm, position: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Employment type</Label>
                  <Select
                    value={employeeForm.employment_type}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, employment_type: e.target.value })
                    }
                  >
                    {EMPLOYEE_TYPES.map((item) => (
                      <option key={item} value={item}>
                        {humanize(item)}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Status</Label>
                  <Select
                    value={employeeForm.status}
                    onChange={(e) => setEmployeeForm({ ...employeeForm, status: e.target.value })}
                  >
                    {EMPLOYEE_STATUSES.map((item) => (
                      <option key={item} value={item}>
                        {humanize(item)}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Hire date</Label>
                  <Input
                    type="date"
                    value={employeeForm.hire_date}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, hire_date: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Contract end</Label>
                  <Input
                    type="date"
                    value={employeeForm.contract_end_date}
                    onChange={(e) =>
                      setEmployeeForm({ ...employeeForm, contract_end_date: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Salary (USD)</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={employeeForm.salary}
                    onChange={(e) => setEmployeeForm({ ...employeeForm, salary: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Phone</Label>
                  <Input
                    value={employeeForm.phone}
                    onChange={(e) => setEmployeeForm({ ...employeeForm, phone: e.target.value })}
                  />
                </div>
              </div>
              <Button type="submit" disabled={createEmployee.isPending}>
                {createEmployee.isPending ? "Saving…" : "Save employee"}
              </Button>
            </form>
          ) : null}

          <div className="border-border bg-card overflow-hidden rounded-xl border">
            <div className="border-border flex items-center justify-between gap-2 border-b p-4">
              <h2 className="font-display font-semibold">Employee directory</h2>
              <Select
                className="w-44"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All statuses</option>
                {EMPLOYEE_STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            {employees.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-32 w-full" />
              </div>
            ) : (employees.data ?? []).length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No employees yet"
                  description="Add your first team member to unlock HR records and leave management."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                    <tr>
                      <th className="px-4 py-2.5">Employee</th>
                      <th className="px-4 py-2.5">Department</th>
                      <th className="px-4 py-2.5">Role</th>
                      <th className="px-4 py-2.5">Type</th>
                      <th className="px-4 py-2.5">Salary</th>
                      <th className="px-4 py-2.5">Status</th>
                      <th className="px-4 py-2.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(employees.data ?? []).map((employee) => (
                      <tr key={employee.id} className="border-border border-t">
                        <td className="px-4 py-3">
                          <p className="font-medium">{employee.full_name}</p>
                          <p className="text-muted-foreground text-xs">
                            {employee.employee_no} {employee.email ? `· ${employee.email}` : ""}
                          </p>
                        </td>
                        <td className="px-4 py-3">{employee.department || "—"}</td>
                        <td className="px-4 py-3">{employee.position || "—"}</td>
                        <td className="px-4 py-3">{humanize(employee.employment_type)}</td>
                        <td className="px-4 py-3">
                          {employee.salary ? formatMoney(employee.salary, employee.currency) : "—"}
                        </td>
                        <td className="px-4 py-3">
                          <StatusPill status={employee.status} />
                        </td>
                        <td className="px-4 py-3 text-right">
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label={`Delete ${employee.full_name}`}
                            onClick={() => deleteEmployee.mutate(employee.id)}
                            disabled={deleteEmployee.isPending}
                          >
                            <Trash2 className="text-muted-foreground h-4 w-4" />
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : (
        <>
          {showLeaveForm ? (
            <form
              onSubmit={submitLeave}
              className="border-border bg-card space-y-4 rounded-xl border p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold">New leave request</h2>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowLeaveForm(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-1.5 md:col-span-2">
                  <Label>Employee *</Label>
                  <Select
                    required
                    value={leaveForm.employee_id}
                    onChange={(e) => setLeaveForm({ ...leaveForm, employee_id: e.target.value })}
                  >
                    <option value="">Select employee</option>
                    {(employees.data ?? []).map((employee) => (
                      <option key={employee.id} value={employee.id}>
                        {employee.full_name} ({employee.employee_no})
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Leave type</Label>
                  <Select
                    value={leaveForm.leave_type}
                    onChange={(e) => setLeaveForm({ ...leaveForm, leave_type: e.target.value })}
                  >
                    {LEAVE_TYPES.map((item) => (
                      <option key={item} value={item}>
                        {humanize(item)}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Start date *</Label>
                  <Input
                    type="date"
                    required
                    value={leaveForm.start_date}
                    onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>End date *</Label>
                  <Input
                    type="date"
                    required
                    value={leaveForm.end_date}
                    onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5 md:col-span-3">
                  <Label>Reason</Label>
                  <Textarea
                    className="min-h-[40px]"
                    value={leaveForm.reason}
                    onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })}
                  />
                </div>
              </div>
              <Button type="submit" disabled={createLeave.isPending}>
                {createLeave.isPending ? "Submitting…" : "Submit request"}
              </Button>
            </form>
          ) : null}

          <div className="border-border bg-card overflow-hidden rounded-xl border">
            <div className="border-border border-b p-4">
              <h2 className="font-display font-semibold">Leave requests</h2>
            </div>
            {leave.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-32 w-full" />
              </div>
            ) : (leave.data ?? []).length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No leave requests"
                  description="Submit a leave request for an employee to get started."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                    <tr>
                      <th className="px-4 py-2.5">Employee</th>
                      <th className="px-4 py-2.5">Type</th>
                      <th className="px-4 py-2.5">Dates</th>
                      <th className="px-4 py-2.5">Days</th>
                      <th className="px-4 py-2.5">Reason</th>
                      <th className="px-4 py-2.5">Status</th>
                      <th className="px-4 py-2.5 text-right">Decision</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(leave.data ?? []).map((request) => (
                      <tr key={request.id} className="border-border border-t">
                        <td className="px-4 py-3">
                          <p className="font-medium">{request.employee_name}</p>
                          <p className="text-muted-foreground text-xs">
                            {request.employee_department || "—"}
                          </p>
                        </td>
                        <td className="px-4 py-3">{humanize(request.leave_type)}</td>
                        <td className="px-4 py-3 text-xs">
                          {request.start_date} → {request.end_date}
                        </td>
                        <td className="px-4 py-3">{request.days}</td>
                        <td className="max-w-[200px] truncate px-4 py-3">
                          {request.reason || "—"}
                        </td>
                        <td className="px-4 py-3">
                          <StatusPill status={request.status} />
                        </td>
                        <td className="px-4 py-3 text-right">
                          {request.status === "pending" ? (
                            <div className="flex justify-end gap-1.5">
                              <Button
                                size="sm"
                                onClick={() =>
                                  decideLeave.mutate({ id: request.id, decision: "approve" })
                                }
                                disabled={decideLeave.isPending}
                              >
                                Approve
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() =>
                                  decideLeave.mutate({ id: request.id, decision: "reject" })
                                }
                                disabled={decideLeave.isPending}
                              >
                                Reject
                              </Button>
                            </div>
                          ) : (
                            <span className="text-muted-foreground text-xs">Decided</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
