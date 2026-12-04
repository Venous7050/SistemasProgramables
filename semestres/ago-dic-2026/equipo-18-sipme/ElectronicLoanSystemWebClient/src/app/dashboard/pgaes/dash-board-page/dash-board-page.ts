import { DatePipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import {
  LucideArchive,
  LucideArrowLeftRight,
  LucideArrowRight,
  LucideCircleCheck,
  LucideClock,
  LucideGraduationCap,
  LucideLayers,
  LucideLayoutDashboard,
  LucidePackage,
  LucideRefreshCw,
  LucideTrendingUp,
  LucideUsers,
} from '@lucide/angular';
import { catchError, forkJoin, of } from 'rxjs';
import { AuthService } from '../../../auth/services/auth.service';
import { Roles } from '../../../auth/utils/constants';
import { BucketService } from '../../../buckets/services/bucket.service';
import { GroupService } from '../../../groups/services/group.service';
import { LoanService } from '../../../loans/services/loan.service';
import { MaterialService } from '../../../materials/services/material.service';
import { StudentService } from '../../../students/services/student.service';

type RecentLoanFilter = 'all' | 'active';

interface QuickLinkItem {
  label: string;
  description: string;
  path: string;
  icon: 'loans' | 'materials' | 'buckets' | 'students' | 'groups';
}

@Component({
  selector: 'app-dash-board-page',
  imports: [
    DatePipe,
    RouterLink,
    LucideArchive,
    LucideArrowLeftRight,
    LucideArrowRight,
    LucideCircleCheck,
    LucideClock,
    LucideGraduationCap,
    LucideLayers,
    LucideLayoutDashboard,
    LucidePackage,
    LucideRefreshCw,
    LucideTrendingUp,
    LucideUsers,
  ],
  templateUrl: './dash-board-page.html',
})
export class DashBoardPage {
  protected readonly authService = inject(AuthService);
  private readonly loanService = inject(LoanService);
  private readonly materialService = inject(MaterialService);
  private readonly studentService = inject(StudentService);
  private readonly bucketService = inject(BucketService);
  private readonly groupService = inject(GroupService);

  protected readonly user = this.authService.user;
  protected readonly isAdmin = computed(
    () => this.authService.role() === Roles.ADMIN
  );
  protected readonly isStudent = computed(
    () => this.authService.role() === Roles.STUDENT
  );

  protected readonly recentLoanFilter = signal<RecentLoanFilter>('all');
  private readonly refreshTick = signal(0);

  protected readonly activeLoansResource = rxResource({
    params: () => ({
      role: this.authService.role(),
      tick: this.refreshTick(),
    }),
    stream: ({ params }) => {
      if (!params.role) return of(null);
      return this.loanService.getAll({ page: 1, size: 5, status: 'active' });
    },
  });

  protected readonly finishedLoansResource = rxResource({
    params: () => ({
      role: this.authService.role(),
      tick: this.refreshTick(),
    }),
    stream: ({ params }) => {
      if (!params.role) return of(null);
      return this.loanService.getAll({ page: 1, size: 1, status: 'finished' });
    },
  });

  protected readonly recentLoansResource = rxResource({
    params: () => ({
      role: this.authService.role(),
      filter: this.recentLoanFilter(),
      tick: this.refreshTick(),
    }),
    stream: ({ params }) => {
      if (!params.role) return of(null);
      return this.loanService.getAll({
        page: 1,
        size: 6,
        status: params.filter === 'active' ? 'active' : undefined,
      });
    },
  });

  protected readonly materialsResource = rxResource({
    params: () => ({
      role: this.authService.role(),
      tick: this.refreshTick(),
    }),
    stream: ({ params }) => {
      if (!params.role) return of(null);
      return this.materialService.getAll({ page: 1, size: 5 });
    },
  });

  protected readonly adminOverviewResource = rxResource({
    params: () => ({
      isAdmin: this.isAdmin(),
      tick: this.refreshTick(),
    }),
    stream: ({ params }) => {
      if (!params.isAdmin) return of(null);

      return forkJoin({
        students: this.studentService
          .getAll({ page: 1, size: 1 })
          .pipe(catchError(() => of(null))),
        buckets: this.bucketService
          .getAll({ page: 1, size: 5 })
          .pipe(catchError(() => of(null))),
        groups: this.groupService
          .getAll({ page: 1, size: 1 })
          .pipe(catchError(() => of(null))),
      });
    },
  });

  protected readonly activeLoansCount = computed(
    () => this.activeLoansResource.value()?.totalCount ?? 0
  );
  protected readonly finishedLoansCount = computed(
    () => this.finishedLoansResource.value()?.totalCount ?? 0
  );
  protected readonly totalLoansCount = computed(
    () => this.activeLoansCount() + this.finishedLoansCount()
  );
  protected readonly returnRate = computed(() => {
    const total = this.totalLoansCount();
    if (total === 0) return 0;
    return Math.round((this.finishedLoansCount() / total) * 100);
  });

  protected readonly materialsCount = computed(
    () => this.materialsResource.value()?.totalCount ?? 0
  );
  protected readonly studentsCount = computed(
    () => this.adminOverviewResource.value()?.students?.totalCount ?? 0
  );
  protected readonly bucketsCount = computed(
    () => this.adminOverviewResource.value()?.buckets?.totalCount ?? 0
  );
  protected readonly groupsCount = computed(
    () => this.adminOverviewResource.value()?.groups?.totalCount ?? 0
  );

  protected readonly recentLoans = computed(
    () => this.recentLoansResource.value()?.items ?? []
  );
  protected readonly recentMaterials = computed(
    () => this.materialsResource.value()?.items ?? []
  );
  protected readonly recentBuckets = computed(
    () => this.adminOverviewResource.value()?.buckets?.items ?? []
  );

  protected readonly isRefreshing = computed(
    () =>
      this.activeLoansResource.isLoading() ||
      this.finishedLoansResource.isLoading() ||
      this.recentLoansResource.isLoading() ||
      this.materialsResource.isLoading() ||
      (this.isAdmin() && this.adminOverviewResource.isLoading())
  );

  protected readonly hasLoadError = computed(() =>
    Boolean(
      this.activeLoansResource.error() ||
        this.finishedLoansResource.error() ||
        this.recentLoansResource.error() ||
        this.materialsResource.error()
    )
  );

  protected readonly quickLinks = computed<QuickLinkItem[]>(() => {
    if (this.isAdmin()) {
      return [
        {
          label: 'Préstamos',
          description: 'Registrar salidas y devoluciones',
          path: '/panel/prestamos',
          icon: 'loans',
        },
        {
          label: 'Materiales',
          description: 'Catálogo de inventario y QR',
          path: '/panel/materiales',
          icon: 'materials',
        },
        {
          label: 'Cajones',
          description: 'Organizar contenedores físicos',
          path: '/panel/cajones',
          icon: 'buckets',
        },
        {
          label: 'Estudiantes',
          description: 'Gestionar alumnos y accesos',
          path: '/panel/estudiantes',
          icon: 'students',
        },
        {
          label: 'Grupos',
          description: 'Administrar grupos académicos',
          path: '/panel/grupos',
          icon: 'groups',
        },
      ];
    }

    return [
      {
        label: 'Mis Préstamos',
        description: 'Ver préstamos activos e historial',
        path: '/panel/prestamos',
        icon: 'loans',
      },
      {
        label: 'Materiales',
        description: 'Explorar catálogo y códigos QR',
        path: '/panel/materiales',
        icon: 'materials',
      },
    ];
  });

  protected setRecentLoanFilter(filter: RecentLoanFilter) {
    this.recentLoanFilter.set(filter);
  }

  protected refreshDashboard() {
    this.refreshTick.update(v => v + 1);
  }
}
