# Distributed under the OSI-approved BSD 3-Clause License.  See accompanying
# file Copyright.txt or https://cmake.org/licensing for details.

cmake_minimum_required(VERSION ${CMAKE_VERSION}) # this file comes with cmake

# If CMAKE_DISABLE_SOURCE_CHANGES is set to true and the source directory is an
# existing directory in our source tree, calling file(MAKE_DIRECTORY) on it
# would cause a fatal error, even though it would be a no-op.
if(NOT EXISTS "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/tools/usb_submcu/pico-sdk-2.2.0/tools/pioasm")
  file(MAKE_DIRECTORY "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/tools/usb_submcu/pico-sdk-2.2.0/tools/pioasm")
endif()
file(MAKE_DIRECTORY
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pioasm"
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pioasm-install"
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/tmp"
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/src/pioasmBuild-stamp"
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/src"
  "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/src/pioasmBuild-stamp"
)

set(configSubDirs )
foreach(subDir IN LISTS configSubDirs)
    file(MAKE_DIRECTORY "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/src/pioasmBuild-stamp/${subDir}")
endforeach()
if(cfgdir)
  file(MAKE_DIRECTORY "C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico/docs/7355_R3_Acceptance_20261128_Rev0/uart_diagnostic_v2/build/pico-sdk/src/rp2_common/pico_status_led/pioasm/src/pioasmBuild-stamp${cfgdir}") # cfgdir has leading slash
endif()
