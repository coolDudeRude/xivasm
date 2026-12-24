include(init.s)

define(M_SIZE, 100)

_main:
  asis "echo LOG_INFO(`==== WRITING TO MEMORY ====')"
  FOR(%i, 0, %i < M_SIZE, `store %i, [%i+1]', `
    mwrite [%i], [200+%i]
    sprintf %_out, "MWRITE(${i}) = %s", [200+%i]
    asis "echo ${_out}"
  ')

  asis "echo LOG_INFO(`==== READING BACK MEMORY ====')"
  FOR(%i, 0, %i < M_SIZE, `store %i, [%i+1]', `
    mread [%i]
    store data
    sprintf %_out, "ADDR(${i}) = %s", [data]
    asis "echo ${_out}"
    eval [data != (200+%i)]
    jif _error_mval_mismatch

  ')
  ret [0]

_error_mval_mismatch:
  asis "echo LOG_ERROR(`| ^^^^^---- Value Mismatch!')"
  ret [data]
