// Escritor de Excel (se carga solo cuando Dirección descarga una planilla)
import {utils,writeFile} from 'xlsx';
window.XLSX={utils,writeFile};
