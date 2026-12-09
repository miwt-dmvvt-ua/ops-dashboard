export interface MetricPair {
  last_24h: number;
  ytd: number;
}

export interface MprsData {
  lastUpdated: string;
  distressSignals: MetricPair;
  sarOperations: MetricPair;
  rescuedPersons: MetricPair;
  vesselEscort: MetricPair;
  safetyCalls: MetricPair;
  sarUnits: {
    onDuty: number;
    total: number;
  };
}

export interface PortStatusItem {
  name: string;
  status: 'без обмежень' | 'з обмеженнями' | 'призупинено' | 'закритий';
  format: string;
}

export interface ChannelStatus {
  name: string;
  status: string;
  condition: 'норма' | 'увага' | 'обмежено' | 'закрито';
  notes?: string;
}

export interface AmpuData {
  lastUpdated: string;
  portsStatus: PortStatusItem[];
  channels: ChannelStatus[];
}

export interface ItemGroupWithList {
  count: number;
  items: string[];
}

export interface PortSecurityData {
  currentDate: string;
  lastUpdated: string;
  ports: {
    total: number;
    open: ItemGroupWithList;
    closed: ItemGroupWithList;
    inactive: ItemGroupWithList;
  };
  portFacilities: {
    total: number;
    open: ItemGroupWithList;
    inactive: ItemGroupWithList;
  };
  complianceActsCount: number;
  securityPlans: {
    activeCount: number;
    inactiveCount: number;
  };
  vessels: {
    uaFlagConventionalCount: number;
    issuedCertificatesCount: number;
  };
}

export interface DashboardFullData {
  mprs: MprsData;
  ampu: AmpuData;
  portSecurity: PortSecurityData;
}
