import React, { useState, useEffect } from 'react';
import { 
  Search, 
  Filter, 
  AlertTriangle, 
  Shield, 
  User, 
  MoreVertical,
  UserX,
  Lock,
  Unlock,
  Eye,
  RefreshCw
} from 'lucide-react';
import { employeesAPI, adminAPI } from '../utils/api';

const Users = () => {
  const [employees, setEmployees] = useState([]);
  const [filteredEmployees, setFilteredEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterRisk, setFilterRisk] = useState('all');
  const [filterDepartment, setFilterDepartment] = useState('all');
  const [actionLoading, setActionLoading] = useState({});

  useEffect(() => {
    fetchEmployees();
  }, []);

  useEffect(() => {
    filterEmployees();
  }, [employees, searchTerm, filterRisk, filterDepartment]);

  const fetchEmployees = async () => {
    try {
      setLoading(true);
      const response = await employeesAPI.getAll();
      setEmployees(response.data);
    } catch (err) {
      setError('Failed to load employees');
      console.error('Users error:', err);
    } finally {
      setLoading(false);
    }
  };

  const filterEmployees = () => {
    let filtered = employees;

    // Search filter
    if (searchTerm) {
      filtered = filtered.filter(emp => 
        emp.Name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        emp.EmployeeID.toLowerCase().includes(searchTerm.toLowerCase()) ||
        emp.Department.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Risk filter
    if (filterRisk !== 'all') {
      filtered = filtered.filter(emp => emp.ThreatLevel === filterRisk);
    }

    // Department filter
    if (filterDepartment !== 'all') {
      filtered = filtered.filter(emp => emp.Department === filterDepartment);
    }

    setFilteredEmployees(filtered);
  };

  const handleAdminAction = async (action, employeeId) => {
    setActionLoading(prev => ({ ...prev, [employeeId]: action }));
    
    try {
      let response;
      switch (action) {
        case 'terminate':
          response = await adminAPI.terminateSession(employeeId);
          break;
        case 'restrict':
          response = await adminAPI.restrictAccess(employeeId);
          break;
        case 'restore':
          response = await adminAPI.restoreAccess(employeeId);
          break;
        default:
          throw new Error('Invalid action');
      }
      
      // Refresh employee data
      await fetchEmployees();
      
      // Show success message (you could add a toast notification here)
      console.log(response.data.message);
      
    } catch (err) {
      console.error('Admin action error:', err);
      // Show error message
    } finally {
      setActionLoading(prev => ({ ...prev, [employeeId]: null }));
    }
  };

  const getRiskBadge = (threatLevel, riskScore) => {
    const colors = {
      'Low': 'bg-green-100 text-green-800',
      'Medium': 'bg-yellow-100 text-yellow-800',
      'High': 'bg-red-100 text-red-800'
    };
    
    return (
      <span className={`px-2 py-1 rounded-full text-xs font-medium ${colors[threatLevel]}`}>
        {threatLevel} ({riskScore?.toFixed(1) || 0})
      </span>
    );
  };

  const getStatusBadge = (sessionStatus, accessLevel) => {
    if (sessionStatus === 'terminated') {
      return <span className="px-2 py-1 bg-red-100 text-red-800 rounded-full text-xs font-medium">Terminated</span>;
    }
    if (accessLevel === 'restricted') {
      return <span className="px-2 py-1 bg-orange-100 text-orange-800 rounded-full text-xs font-medium">Restricted</span>;
    }
    return <span className="px-2 py-1 bg-green-100 text-green-800 rounded-full text-xs font-medium">Active</span>;
  };

  const departments = [...new Set(employees.map(emp => emp.Department))];

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-gray-200 rounded w-1/4"></div>
          <div className="h-10 bg-gray-200 rounded"></div>
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-200 rounded"></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Employee Management</h1>
          <p className="text-gray-600 mt-1">Monitor and manage employee security status</p>
        </div>
        <button
          onClick={fetchEmployees}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors flex items-center space-x-2"
        >
          <RefreshCw className="h-4 w-4" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {/* Search */}
          <div className="relative">
            <Search className="h-5 w-5 text-gray-400 absolute left-3 top-3" />
            <input
              type="text"
              placeholder="Search employees..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Risk Filter */}
          <select
            value={filterRisk}
            onChange={(e) => setFilterRisk(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="all">All Risk Levels</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>

          {/* Department Filter */}
          <select
            value={filterDepartment}
            onChange={(e) => setFilterDepartment(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="all">All Departments</option>
            {departments.map(dept => (
              <option key={dept} value={dept}>{dept}</option>
            ))}
          </select>

          {/* Results Count */}
          <div className="flex items-center text-sm text-gray-600">
            <Filter className="h-4 w-4 mr-2" />
            {filteredEmployees.length} of {employees.length} employees
          </div>
        </div>
      </div>

      {/* Employee Table */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Employee
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Department
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Risk Level
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Suspicious Activity
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {filteredEmployees.map((employee) => (
                <tr key={employee.EmployeeID} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <div className="flex-shrink-0 h-10 w-10">
                        <div className="h-10 w-10 rounded-full bg-gray-300 flex items-center justify-center">
                          <User className="h-5 w-5 text-gray-600" />
                        </div>
                      </div>
                      <div className="ml-4">
                        <div className="text-sm font-medium text-gray-900">{employee.Name}</div>
                        <div className="text-sm text-gray-500">{employee.EmployeeID}</div>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm text-gray-900">{employee.Department}</div>
                    <div className="text-sm text-gray-500">{employee.Location}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {getRiskBadge(employee.ThreatLevel, employee.PredictedRisk)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {getStatusBadge(employee.session_status, employee.access_level)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center space-x-2">
                      {employee.IsAnomaly && (
                        <span className="flex items-center text-red-600 text-sm">
                          <AlertTriangle className="h-4 w-4 mr-1" />
                          Anomaly
                        </span>
                      )}
                      {employee.LoginHistory > 40 && (
                        <span className="text-orange-600 text-sm">High Login</span>
                      )}
                      {employee['DataDownloaded(MB)'] > 3000 && (
                        <span className="text-red-600 text-sm">Large Downloads</span>
                      )}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                    <div className="flex items-center space-x-2">
                      {employee.session_status !== 'terminated' ? (
                        <button
                          onClick={() => handleAdminAction('terminate', employee.EmployeeID)}
                          disabled={actionLoading[employee.EmployeeID] === 'terminate'}
                          className="text-red-600 hover:text-red-900 disabled:opacity-50"
                          title="Terminate Session"
                        >
                          <UserX className="h-4 w-4" />
                        </button>
                      ) : (
                        <button
                          onClick={() => handleAdminAction('restore', employee.EmployeeID)}
                          disabled={actionLoading[employee.EmployeeID] === 'restore'}
                          className="text-green-600 hover:text-green-900 disabled:opacity-50"
                          title="Restore Access"
                        >
                          <Unlock className="h-4 w-4" />
                        </button>
                      )}
                      
                      {employee.access_level !== 'restricted' ? (
                        <button
                          onClick={() => handleAdminAction('restrict', employee.EmployeeID)}
                          disabled={actionLoading[employee.EmployeeID] === 'restrict'}
                          className="text-orange-600 hover:text-orange-900 disabled:opacity-50"
                          title="Restrict Access"
                        >
                          <Lock className="h-4 w-4" />
                        </button>
                      ) : (
                        <button
                          onClick={() => handleAdminAction('restore', employee.EmployeeID)}
                          disabled={actionLoading[employee.EmployeeID] === 'restore'}
                          className="text-green-600 hover:text-green-900 disabled:opacity-50"
                          title="Restore Full Access"
                        >
                          <Unlock className="h-4 w-4" />
                        </button>
                      )}
                      
                      <button
                        className="text-blue-600 hover:text-blue-900"
                        title="View Details"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {filteredEmployees.length === 0 && !loading && (
        <div className="text-center py-12">
          <User className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No employees found</h3>
          <p className="text-gray-600">Try adjusting your search or filter criteria.</p>
        </div>
      )}
    </div>
  );
};

export default Users;
