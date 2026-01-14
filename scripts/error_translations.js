function translateError(errorCode) {
  const translations = {
  "RATE_LIMIT_EXCEEDED": "Has realizado demasiadas consultas. Espera 1 minuto e intenta nuevamente.",
  "INVALID_RUT": "El RUT ingresado no es válido. Verifica el formato (ej: 12345678-9).",
  "VALIDATION_FAILED": "Los datos ingresados no son válidos. Revisa la información.",
  "CONFLICT_DETECTED": "Este horario ya no está disponible. Por favor, elige otro.",
  "CALENDAR_SYNC_ERROR": "No se pudo sincronizar con el calendario. Intenta nuevamente en unos minutos.",
  "UNAUTHORIZED": "No tienes permisos para realizar esta acción.",
  "LUXON_NOT_AVAILABLE": "Error del servidor. Por favor, contacta al administrador.",
  "PROFESSIONAL_NOT_FOUND": "Profesional no encontrado.",
  "SYSTEM_ERROR": "Ocurrió un error inesperado. Intenta nuevamente.",
  "BLOCKED_USER": "Tu cuenta ha sido bloqueada por violaciones repetidas.",
  "INVALID_INPUT": "Los datos proporcionados no son correctos.",
  "DATABASE_ERROR": "Error de conexión con la base de datos. Intenta más tarde."
};
  
  return translations[errorCode] || 'Error desconocido. Contacta al soporte.';
}

// Usage: const message = translateError('VALIDATION_FAILED');
